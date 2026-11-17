"""Build the discrete MiniRacer/V8/ICU overlay from fixed public inputs on Windows.

This tool creates build-only caches and an explicit overlay manifest. It never
modifies a wheel, an installed application, or an existing release candidate.
An authenticated isolated MSVC 14.44 input layout is a prerequisite; the Windows
SDK is unpacked from fixed Microsoft NuGet packages. Neither toolchain is
installed on the host, and the author's Visual Studio is never a fallback.
"""
from __future__ import annotations

import argparse
import base64
from contextlib import contextmanager
import ctypes
import difflib
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tarfile
import time
import tomllib
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.agent._common import AgentToolError, make_log_path, run_monitored  # noqa: E402

V8_REVISION = "307108153d1e35e6e74528ee55f97b0cd59bf182"
V8_VERSION = "15.7.112.43"
ICU_REVISION = "c670d124c9b6aa92c0b492cf543808300e0e6103"
ICU_VERSION = "78.2"
FRONTEND_REVISION = "95b89887e74103a91747bca45a1e35ff0e1b81c3"
DEPOT_REVISION = "a03dfbf7f2d1cefa2795d81d59ca4f16c8616a8f"
DEPOT_CIPD_VERSION = "git_revision:7a04966073ee0fee4501e766b6200e98faae91b1"
DEPOT_CIPD_SHA256 = "453cc58cc06b84f0d6566c112b8e86a4784db391388dd1870065c55e8c369ebf"
DEPOT_BOOTSTRAP_NAME = "bootstrap-2@3_11_8_chromium_35_bin"
DEPOT_BRIDGE_PREIMAGES = {
    "cipd.bat": "4b172599ba46f9d04b85c3c57dc6f86a54f2af44e5502a9f5861c79a0fc8248a",
    "vpython3.bat": "e0104fdf826d1b2dddca10266553563319d4fc7179f839e5a60f732d99a4a2d7",
    "gclient.bat": "7dff2374a7607dadf00be550295d748c8c883a536634158d95b502c88d6aa56d",
}
DEPOT_BOOTSTRAP_SOURCE_HASHES = {
    "cipd_client_version": "f188390ebbed3bc7d56666f14ded7f842d7f99fd8ed4d1320cb072cc1fc83b7d",
    "cipd_client_version.digests": "2cfbf438446b495465d7d145f18acf253466637f3220b0296bb1451fd8148bea",
    "bootstrap/manifest.txt": "32e13755a7b71e5f92fa070d8f3055c37c3d4663b165c455c533784d53683336",
    "bootstrap/bootstrap.py": "c120e4cce6539d7b1e61b4eb74e0cb65751e2fc805b6ee090d85224cff547cc8",
    "cipd_manifest.txt": "fa9957083ad0ffd83eae87ff4073e19e10c97041ffbd2efde1dddd7a15417f69",
    "cipd_manifest.versions": "f84a18f90208c6f196323e1a30d855ea1524ea9f37b9bea3f7008b3b241de15a",
}
BUILD_REVISION = "aa268127b8cc571ebc60f200d052a09d27231843"
BUILDTOOLS_REVISION = "8790f824690e131a78f36e80ecc05a9272f061c8"
SDK_PACKAGE_VERSION = "10.0.28000.2270"
SDK_LAYOUT_VERSION = "10.0.28000.0"
FRONTEND_PATCH_PATH = "packaging/patches/mini-racer-0.14.1-v8-15.7.patch"
FRONTEND_PATCH_SHA256 = "ec12801c96c6c099cc4f9e011052068d0bab0a1384abc269f1177f650d8bed07"
PRIOR_FRONTEND_PATCH_SHA256 = "448fb71e7ca01b3ac6534dbea82daa010ce9a43cab19e33fc8d0fe47a48eabec"
PRIOR_FRONTEND_PATCH_PATH = "packaging/patches/mini-racer-0.14.1-v8-15.7-r1.patch"
SOURCE_REVISIONS = {
    "v8": V8_REVISION, "v8/build": BUILD_REVISION, "v8/buildtools": BUILDTOOLS_REVISION,
    "v8/third_party/abseil-cpp": "9aa0c314d9bd021e48f0193f0af3316a7e8bec63",
    "v8/third_party/highway/src": "2607d3b5b0113992fe84d3848859eae13b3b52c1",
    "v8/third_party/icu": ICU_REVISION,
    "v8/third_party/libc++/src": "97b436da4c33663581d394f4ee0a5977fc38c2f4",
    "v8/third_party/partition_alloc": "1b65ca87736e9edb51911e15915573bf4cda7245",
    "v8/third_party/rust": "98ef22e4e02f422db2bbb66d334adf010e716bbd",
    "v8/third_party/simdutf": "f7356eed293f8208c40b3c1b344a50bd70971983",
    "v8/third_party/zlib": "456ae730017b9b4bd3371927abc82627fd51feef",
    "depot_tools": DEPOT_REVISION,
}
CHROMIUM_LICENSE_INPUT = {
    "url": "https://chromium.googlesource.com/chromium/src/+/4b3d0dabb8250b6f152d2d85d79e7706e309d087/LICENSE?format=TEXT",
    "sha256": "363eddfec00830d4826f38173bd40a17eeada40a947a8d93b935371a1ae5a6d1",
}
LLVM_BASE_REVISION = "62397f8b3c3986f54187ce08f00b3448ea1f8880"
LLVM_REPORTED_REVISION = "86922d51225db089fffb99475eefc4904f79e3c8"
LLVM_LICENSE_INPUTS = {
    "compiler-rt-LICENSE.txt": {
        "url": "https://chromium.googlesource.com/external/github.com/llvm/llvm-project/+/" + LLVM_BASE_REVISION + "/compiler-rt/LICENSE.TXT?format=TEXT",
        "sha256": "acd8b9d542a864980fe57ce4168b2cffb854ad9b4fe2a0c6520243644cd85b23",
    },
    "project-LICENSE.txt": {
        "url": "https://chromium.googlesource.com/external/github.com/llvm/llvm-project/+/" + LLVM_BASE_REVISION + "/LICENSE.TXT?format=TEXT",
        "sha256": "e3b90adbb5ec4f2336c55b0f4944e39b9946f46654eb97e72634aa61869f7f63",
    },
}
FRONTEND_ADAPTATIONS = {
    "cancelable_task_runner.cc": [(b"  future_promise_.get_future().get();",
                                  b"  static_cast<void>(future_promise_.get_future().get());")],
    "value.cc": [(b"rstr->Utf8LengthV2(isolate)", b"rstr->Utf8Length(isolate)"),
                 (b"rstr->WriteUtf8V2(isolate, msg.data(), capacity)", b"rstr->WriteUtf8(isolate, msg.data(), capacity)")],
    "js_callback_maker.cc": [
        (b"  const v8::Local<v8::Value> data_value = info.Data();",
         b"  const v8::Local<v8::Data> callback_data = info.DataV2();\n"
         b"  if (!callback_data->IsValue()) {\n"
         b"    return;\n"
         b"  }\n"
         b"  const v8::Local<v8::Value> data_value = callback_data.As<v8::Value>();")],
}
INPUTS = {
    "mini-racer-source.tar.gz": {
        "url": "https://codeload.github.com/bpcreech/PyMiniRacer/tar.gz/" + FRONTEND_REVISION,
        "sha256": "9e4b2e23e8bd8e9ba47fbe5e799c31934c275bd2b7997f4ef8ac998cb4f5bd87",
    },
    "microsoft.windows.sdk.cpp.10.0.28000.2270.nupkg": {
        "url": "https://api.nuget.org/v3-flatcontainer/microsoft.windows.sdk.cpp/10.0.28000.2270/microsoft.windows.sdk.cpp.10.0.28000.2270.nupkg",
        "sha256": "0a4887a64d1b17128f9ffd80032f20debabf943f34eea927aac00cc46cb32879",
    },
    "microsoft.windows.sdk.cpp.x64.10.0.28000.2270.nupkg": {
        "url": "https://api.nuget.org/v3-flatcontainer/microsoft.windows.sdk.cpp.x64/10.0.28000.2270/microsoft.windows.sdk.cpp.x64.10.0.28000.2270.nupkg",
        "sha256": "72076d00b16c3882bf9eab0c80e350f33d8bc65e5f29e2f0e9b66a3f2569ccb1",
    },
    "microsoft.windows.sdk.cpp.x86.10.0.28000.2270.nupkg": {
        "url": "https://api.nuget.org/v3-flatcontainer/microsoft.windows.sdk.cpp.x86/10.0.28000.2270/microsoft.windows.sdk.cpp.x86.10.0.28000.2270.nupkg",
        "sha256": "5bf7b8811cd8e7640b5475ddbbf0a873f90077622c73bc6f6c2f1d368d5d55e3",
    },
    "microsoft.debugging.platform.dbgeng.20260319.1511.0.nupkg": {
        "url": "https://api.nuget.org/v3-flatcontainer/microsoft.debugging.platform.dbgeng/20260319.1511.0/microsoft.debugging.platform.dbgeng.20260319.1511.0.nupkg",
        "sha256": "875678516f9ceed4a1c8b9b106d165106fcaa38723ad7c584c47b95b231600de",
    },
}
GN_ARGS = {
    "is_debug": False,
    "is_clang": True,
    "v8_use_external_startup_data": False,
    "v8_monolithic": True,
    "v8_monolithic_for_shared_library": True,
    "target_cpu": "x64",
    "v8_target_cpu": "x64",
    "v8_custom_deps": "//custom_deps/mini_racer",
    "symbol_level": 1,
    "use_remoteexec": False,
    "use_siso": False,
}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def artifact(path: Path) -> dict:
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}


def adapt_frontend_sources(base_files: dict[str, bytes], patch: bytes,
                           adaptations: dict | None = None) -> dict[str, bytes]:
    """Apply only the reviewed API adaptation and verify its exact declared diff."""
    adapted = dict(base_files)
    difference = ""
    selected = FRONTEND_ADAPTATIONS if adaptations is None else adaptations
    for name in sorted(selected):
        source = base_files[name]
        changed = source
        for before, after in selected[name]:
            if changed.count(before) != 1:
                raise AgentToolError(f"Frontend patch context is not unique: {name}")
            changed = changed.replace(before, after)
        difference += "".join(difflib.unified_diff(source.decode().splitlines(keepends=True),
            changed.decode().splitlines(keepends=True), fromfile="a/" + name, tofile="b/" + name))
        adapted[name] = changed
    if difference.encode("utf-8") != patch:
        raise AgentToolError("Declared frontend patch differs from the compatible API adaptation")
    return adapted


def collect_license_files(v8: Path, graph: dict) -> dict:
    """Follow source ancestry and declared license files, including vendored crates."""
    folders = {v8}
    for label, description in graph.items():
        for source in description.get("sources", []):
            if not source.startswith("//") or source.startswith("//out/"):
                continue
            parent = (v8 / source[2:]).parent
            while parent.is_relative_to(v8):
                if parent.is_dir():
                    folders.add(parent)
                if parent == v8:
                    break
                parent = parent.parent
        folder = v8 / label.split(":", 1)[0].removeprefix("//")
        if folder.is_dir():
            folders.add(folder)
    records, readmes = {}, []
    for folder in sorted(folders):
        for path in folder.iterdir():
            if path.is_file() and (re.match(r"(?i)^(license|copying|copyright|notice)([._-]|$)", path.name)
                                   or path.name == "README.chromium"):
                records[path.relative_to(v8).as_posix()] = artifact(path)
                if path.name == "README.chromium":
                    readmes.append(path)
    for readme in readmes:
        for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("License File:"):
                relative = line.partition(":")[2].strip()
                path = v8 / relative[2:] if relative.startswith("//") else readme.parent / relative
                if path.is_file() and path.is_relative_to(v8):
                    records[path.relative_to(v8).as_posix()] = artifact(path)
    stdlib = v8 / "third_party/rust-toolchain/share/doc/rustc/COPYRIGHT-library.html"
    if stdlib.is_file():
        records[stdlib.relative_to(v8).as_posix()] = artifact(stdlib)
    return dict(sorted(records.items()))


def parse_pdb_contributions(text: str) -> dict:
    """Retain library compiland provenance and contributions to final PE sections."""
    modules = {}
    current = None
    for line in text.splitlines():
        module = re.match(r"\s*Mod (\d+) \| `(.*)`:", line)
        if module:
            current = int(module[1])
            modules[current] = {"member": PureWindowsPath(module[2]).name,
                                "object_or_library": None, "contributions": []}
        source = re.match(r"\s*Obj: `(.*)`:", line)
        if source and current is not None:
            modules[current]["object_or_library"] = source[1]
        contribution = re.match(r"\s*SC\[(.*?)\]\s*\| mod = (\d+), (\d+):(\d+), size = (\d+),", line)
        if contribution and int(contribution[5]) > 0 and not contribution[1].startswith(".debug"):
            index = int(contribution[2])
            if index not in modules:
                raise AgentToolError("PDB contribution references an unknown module")
            modules[index]["contributions"].append({"section_name": contribution[1],
                "section_index": int(contribution[3]), "offset": int(contribution[4]),
                "reported_bytes": int(contribution[5])})
    return modules


def source_sync_command(depot: Path) -> list:
    """Override the primary ICU checkout using gclient's revision interface."""
    return [depot_python(depot), "-B", depot / "gclient.py", "sync",
            "--revision", "v8@" + V8_REVISION,
            "--revision", "v8/third_party/icu@" + ICU_REVISION,
            "--no-history", "--shallow", "--jobs=2"]


def depot_python(depot: Path) -> Path:
    return depot / DEPOT_BOOTSTRAP_NAME / "python3/bin/python3.exe"


def depot_bridge_bytes() -> dict[str, bytes]:
    """Exact working-source entry points: no updater or cold-bootstrap branch.

    Replacing these three entry points also covers absolute paths and command
    lookup from a depot cwd, which a preceding PATH directory alone cannot do.
    The original blobs, derived blobs and exact diff are retained by the builder.
    """
    header = "@echo off\nsetlocal DisableDelayedExpansion\n"
    cipd = header + 'if not exist "%~dp0.cipd_client.exe" exit /b 2\n'
    for command in ("ensure", "describe", "expand-package-name", "ensure-file-resolve"):
        cipd += 'if /I "%~1"=="' + command + '" goto :RUN\n'
    cipd += 'exit /b 2\n:RUN\n"%~dp0.cipd_client.exe" %*\nexit /b %ERRORLEVEL%\n'
    python = '%~dp0' + DEPOT_BOOTSTRAP_NAME + '\\python3\\bin\\python3.exe'
    return {
        "cipd.bat": cipd.encode("ascii"),
        "vpython3.bat": (header + 'if not exist "%~dp0.cipd_bin\\vpython3.exe" exit /b 2\n'
            '"%~dp0.cipd_bin\\vpython3.exe" %*\nexit /b %ERRORLEVEL%\n').encode("ascii"),
        "gclient.bat": (header + 'if not exist "' + python + '" exit /b 2\n'
            '"' + python + '" -B "%~dp0gclient.py" %*\nexit /b %ERRORLEVEL%\n').encode("ascii"),
    }


def assert_no_zone_identifier(path: Path) -> None:
    """Observe only: a present or unreadable stream is never cleared/unblocked."""
    try:
        with Path(str(path) + ":Zone.Identifier").open("rb"):
            pass
    except FileNotFoundError:
        return
    except OSError as error:
        raise AgentToolError("Cannot establish the native bootstrap input's Zone.Identifier state") from error
    raise AgentToolError("Native bootstrap input has Zone.Identifier; preserve it and stop")


def checked_native_bootstrap_file(path: Path) -> Path:
    from tools.agent.provision_msvc_layout import checked_path
    path = checked_path(path)
    if not path.is_file() or path.stat().st_nlink != 1:
        raise AgentToolError("Native bootstrap requires an ordinary single-link input file")
    assert_no_zone_identifier(path)
    return path


def copy_native_cipd(source: Path, target: Path) -> dict:
    """Reuse the exact producer-pinned executable without changing its metadata."""
    source = checked_native_bootstrap_file(source)
    checked_input(source, DEPOT_CIPD_SHA256)
    before = artifact(source)
    if target.exists():
        checked_native_bootstrap_file(target)
        checked_input(target, DEPOT_CIPD_SHA256)
    else:
        from tools.agent.provision_msvc_layout import checked_path
        checked_path(target, must_exist=False)
        copied = 0
        with source.open("rb") as original, target.open("xb") as destination:
            while chunk := original.read(1024 * 1024):
                copied += len(chunk)
                if copied > before["bytes"]:
                    raise AgentToolError("Native CIPD source changed during its bounded copy")
                destination.write(chunk)
        checked_native_bootstrap_file(target)
        checked_input(target, DEPOT_CIPD_SHA256)
    checked_native_bootstrap_file(source)
    if artifact(source) != before or os.path.samefile(source, target):
        raise AgentToolError("Native CIPD source must remain unchanged and independent of its copy")
    return {"source": str(source), "source_identity": before, "copy": artifact(target),
            "zone_identifier_observation": "Absent on source and copy; no historical claim or metadata change"}


def depot_bootstrap_commands(depot: Path) -> list[tuple[str, list]]:
    """Preserve the producer manifests and postprocessor, using native CLI paths."""
    client = depot / ".cipd_client.exe"
    return [
        ("depot_python_ensure", [client, "ensure", "-log-level", "warning", "-ensure-file",
            depot / "bootstrap/manifest.txt", "-root", depot / DEPOT_BOOTSTRAP_NAME]),
        ("depot_python_postprocess", [depot_python(depot), "-B", depot / "bootstrap/bootstrap.py",
            "--bootstrap-name", DEPOT_BOOTSTRAP_NAME]),
        ("depot_tools_ensure", [client, "ensure", "-log-level", "warning", "-ensure-file",
            depot / "cipd_manifest.txt", "-root", depot / ".cipd_bin"]),
    ]


def checked_input(path: Path, expected: str) -> Path:
    if not path.is_file() or sha256(path) != expected:
        raise AgentToolError(f"Build input SHA-256 mismatch: {path.name}")
    return path


def download(path: Path, specification: dict) -> Path:
    if path.exists():
        return checked_input(path, specification["sha256"])
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    if partial.exists():
        raise AgentToolError(f"Inspect the retained partial download before retrying: {partial}")
    try:
        request = Request(specification["url"], headers={"User-Agent": "PyxCybSim-native-build"})
        with urlopen(request, timeout=45) as response, partial.open("xb") as stream:
            size = 0
            checkpoint = 0
            while data := response.read(1024 * 1024):
                size += len(data)
                if size > 512 * 1024 * 1024:
                    raise AgentToolError("Build input exceeds the 512 MiB download bound")
                stream.write(data)
                if size - checkpoint >= 16 * 1024 * 1024:
                    checkpoint = size
                    print(f"DOWNLOAD_PROGRESS={path.name} BYTES={size}", flush=True)
        checked_input(partial, specification["sha256"])
        partial.replace(path)
    except BaseException:
        if partial.exists():
            partial.unlink()
        raise
    return path


def safe_member(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if (not path.parts or path.is_absolute() or "\\" in name
            or any(part in {".", ".."} or part.endswith((".", " "))
                   or PureWindowsPath(part).is_reserved()
                   or re.search(r'[:<>"|?*\x00-\x1f]', part) for part in path.parts)):
        raise AgentToolError(f"Unsafe build archive path: {name!r}")
    return path


def sdk_member_path(name: str) -> PurePosixPath | None:
    """Normalize the split NuGet libraries to the installed SDK directory layout."""
    path = safe_member(name)
    if path.parts[0] != "c" or len(path.parts) == 1:
        return None
    parts = path.parts[1:]
    if parts[0] in {"um", "ucrt", "ucrt_enclave"}:
        parts = ("Lib", SDK_LAYOUT_VERSION, *parts)
    return PurePosixPath(*parts)


def extract_sdk(packages: list[Path], destination: Path) -> int:
    destination.mkdir(parents=True, exist_ok=True)
    count = 0
    for package in packages:
        with ZipFile(package) as archive:
            for item in archive.infolist():
                if item.is_dir():
                    continue
                relative = sdk_member_path(item.filename)
                if relative is None:
                    continue
                target = destination.joinpath(*relative.parts)
                data = archive.read(item)
                if target.exists() and target.read_bytes() != data:
                    raise AgentToolError(f"Conflicting SDK files: {relative}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                count += 1
                if count % 2000 == 0:
                    print(f"SDK_EXTRACTED_FILES={count}", flush=True)
    return count


def verify_sdk(packages: list[Path], destination: Path) -> dict:
    """Bind the reused unpacked SDK bytes to the fixed package inputs."""
    records = {}
    for package in packages:
        with ZipFile(package) as archive:
            for item in archive.infolist():
                if item.is_dir():
                    continue
                relative = sdk_member_path(item.filename)
                if relative is None:
                    continue
                data = archive.read(item)
                expected = hashlib.sha256(data).hexdigest()
                checked_input(destination.joinpath(*relative.parts), expected)
                records[relative.as_posix()] = {"bytes": len(data), "sha256": expected}
    return dict(sorted(records.items()))


def capture(command: list, cwd: Path, env: dict, timeout: int = 30) -> str:
    return subprocess.run([str(item) for item in command], cwd=cwd, env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=True, timeout=timeout).stdout.strip()


def isolated_vcvars_script(toolset: str) -> str:
    """Supply Chromium's documented vcvars interface from explicit input roots."""
    if toolset != "14.44.35207":
        raise AgentToolError("The isolated adapter requires the qualified 14.44 selector")
    return (
        '@echo off\n'
        'if not "%~2"=="' + SDK_LAYOUT_VERSION + '" exit /b 2\n'
        'set "_PYX_NATIVE_CPU="\n'
        'if /I "%~1"=="amd64" set "_PYX_NATIVE_CPU=x64"\n'
        'if /I "%~1"=="amd64_x86" set "_PYX_NATIVE_CPU=x86"\n'
        'if "%_PYX_NATIVE_CPU%"=="" exit /b 3\n'
        'set "VSINSTALLDIR=%PYX_NATIVE_VS%\\"\n'
        'set "VCINSTALLDIR=%PYX_NATIVE_VS%\\VC\\"\n'
        'set "VCToolsVersion=' + toolset + '"\n'
        'set "VCToolsInstallDir=%PYX_NATIVE_VS%\\VC\\Tools\\MSVC\\' + toolset + '\\"\n'
        'set "WindowsSdkDir=%PYX_NATIVE_SDK%\\"\n'
        'set "WindowsSdkVersion=' + SDK_LAYOUT_VERSION + '\\"\n'
        'set "WindowsSdkLibVersion=' + SDK_LAYOUT_VERSION + '\\"\n'
        'set "WindowsSdkBinPath=%PYX_NATIVE_SDK%\\bin\\"\n'
        'set "WindowsSdkVerBinPath=%PYX_NATIVE_SDK%\\bin\\' + SDK_LAYOUT_VERSION + '\\"\n'
        'set "UniversalCRTSdkDir=%PYX_NATIVE_SDK%\\"\n'
        'set "UCRTVersion=' + SDK_LAYOUT_VERSION + '"\n'
        'set "INCLUDE=%VCToolsInstallDir%include;%WindowsSdkDir%Include\\' + SDK_LAYOUT_VERSION + '\\ucrt;'
        '%WindowsSdkDir%Include\\' + SDK_LAYOUT_VERSION + '\\shared;'
        '%WindowsSdkDir%Include\\' + SDK_LAYOUT_VERSION + '\\um;'
        '%WindowsSdkDir%Include\\' + SDK_LAYOUT_VERSION + '\\winrt"\n'
        'set "LIB=%VCToolsInstallDir%lib\\%_PYX_NATIVE_CPU%;'
        '%WindowsSdkDir%Lib\\' + SDK_LAYOUT_VERSION + '\\ucrt\\%_PYX_NATIVE_CPU%;'
        '%WindowsSdkDir%Lib\\' + SDK_LAYOUT_VERSION + '\\um\\%_PYX_NATIVE_CPU%"\n'
        'set "LIBPATH=%LIB%"\n'
        'set "PATH=%VCToolsInstallDir%bin\\Hostx64\\%_PYX_NATIVE_CPU%;'
        '%WindowsSdkVerBinPath%x64;%PATH%"\n'
        'exit /b 0\n')


def windows_file_version(path: Path) -> str:
    """Read the OS file's fixed version resource without loading that file."""
    api = ctypes.WinDLL("version", use_last_error=True)
    api.GetFileVersionInfoSizeW.argtypes = (ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32))
    api.GetFileVersionInfoSizeW.restype = ctypes.c_uint32
    api.GetFileVersionInfoW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p)
    api.GetFileVersionInfoW.restype = ctypes.c_int
    api.VerQueryValueW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p,
                                  ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint32))
    api.VerQueryValueW.restype = ctypes.c_int
    unused = ctypes.c_uint32()
    size = api.GetFileVersionInfoSizeW(str(path), ctypes.byref(unused))
    if not size or size > 1048576:
        raise AgentToolError("OS build runtime version resource is unavailable")
    data = ctypes.create_string_buffer(size)
    if not api.GetFileVersionInfoW(str(path), 0, size, data):
        raise AgentToolError("OS build runtime version resource could not be read")
    pointer, length = ctypes.c_void_p(), ctypes.c_uint32()
    if not api.VerQueryValueW(data, "\\", ctypes.byref(pointer), ctypes.byref(length)) or length.value < 52:
        raise AgentToolError("OS build runtime has no fixed version resource")
    values = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint32 * 13)).contents
    if values[0] != 0xFEEF04BD:
        raise AgentToolError("Invalid OS build runtime version signature")
    return ".".join(map(str, (values[2] >> 16, values[2] & 65535, values[3] >> 16, values[3] & 65535)))


def os_runtime_build_inputs() -> dict:
    """Declare stock Chromium CopyDlls inputs; these are never payload assets."""
    records = {}
    for architecture, directory in (("x64", "System32"), ("x86", "SysWOW64")):
        names = ("msvcp140.dll", "msvcp140_atomic_wait.dll", "vccorlib140.dll", "vcruntime140.dll")
        if architecture == "x64":
            names += ("vcruntime140_1.dll",)
        for name in names:
            path = Path(os.environ["SystemRoot"]) / directory / name
            if not path.is_file():
                raise AgentToolError("A declared OS build runtime is missing; no alternate source is selected")
            records[architecture + "/" + name] = {"path": str(path), **artifact(path),
                                                   "version": windows_file_version(path)}
    return records


def verify_os_runtime_copies(records: dict, built: Path) -> dict:
    """Check stock CopyDlls output for the selected x64 release target."""
    copied = {}
    for key, record in records.items():
        if not key.startswith("x64/"):
            continue  # The x86 source is inventoried, not claimed copied/loaded.
        name = key.split("/", 1)[1]
        path = built / name
        expected = {field: record[field] for field in ("file", "bytes", "sha256")}
        if not path.is_file() or artifact(path) != expected:
            raise AgentToolError("Stock Chromium OS runtime copy differs from the declared build input")
        copied[name] = artifact(path)
    return copied


class Builder:
    def __init__(self, cache: Path, output: Path, jobs: int, vs: Path | None = None,
                 toolchain_lock: Path | None = None, toolchain_lock_sha256: str | None = None,
                 cipd_client_source: Path | None = None):
        self.cache, self.output, self.jobs = cache, output, jobs
        self.workspace = cache / "workspace"
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.state_file = cache / "BUILD-STATE.json"
        self.state = json.loads(self.state_file.read_text()) if self.state_file.exists() else {
            "schema": "pyxcybsim.math-native-build-state.v1",
            "source_pins": {"v8": V8_REVISION, "icu": ICU_REVISION,
                            "frontend": FRONTEND_REVISION, "depot_tools": DEPOT_REVISION},
            "completed_steps": [], "logs": [],
        }
        if self.state["source_pins"] != {"v8": V8_REVISION, "icu": ICU_REVISION,
                                         "frontend": FRONTEND_REVISION, "depot_tools": DEPOT_REVISION}:
            raise AgentToolError("Existing build cache belongs to different source pins")
        configuration = {"gn_args": GN_ARGS, "sdk_layout": SDK_LAYOUT_VERSION,
                         "inputs": INPUTS, "adapter_revision": 3,
                         "depot_bootstrap": "native-client-exact-entrypoints-v1",
                         "cipd_client_sha256": DEPOT_CIPD_SHA256,
                         "toolchain_lock_sha256": toolchain_lock_sha256,
                         "build_revision": BUILD_REVISION,
                         "buildtools_revision": BUILDTOOLS_REVISION,
                         "frontend_patch_sha256": FRONTEND_PATCH_SHA256}
        if self.state.get("configuration", configuration) != configuration:
            previous = self.state.get("configuration", {})
            original = {key: value for key, value in configuration.items() if key != "frontend_patch_sha256"}
            previous_base = {key: value for key, value in previous.items() if key != "frontend_patch_sha256"}
            previous_patch = previous.get("frontend_patch_sha256")
            failed = [entry for entry in self.state["logs"]
                      if entry["step"] == "ninja" and entry["exit_code"] != 0]
            if (previous_base != original or previous_patch not in {None, PRIOR_FRONTEND_PATCH_SHA256}
                    or "ninja" in self.state["completed_steps"] or not failed):
                raise AgentToolError("Build cache configuration changed; use a separate cache directory")
            if "frontend_cache_transition" in self.state:
                self.state.setdefault("frontend_cache_transition_history", []).append(self.state["frontend_cache_transition"])
            self.state["frontend_cache_transition"] = {
                "reason": "Explicit API adaptation after the original frontend failed under the fixed V8 compiler",
                "base_revision": FRONTEND_REVISION, "patch_sha256": FRONTEND_PATCH_SHA256,
                "previous_frontend_patch_sha256": previous_patch,
                "prior_configuration": previous, "failed_ninja_log": failed[-1]["log"],
                "invalidated_steps": ["frontend-derived-file-verification", "gn", "ninja"],
                "retained_inputs": "Verified original frontend archive and V8 core object cache; GN args and V8/ICU sources unchanged",
            }
            self.state["completed_steps"] = [step for step in self.state["completed_steps"] if step not in {"gn", "ninja"}]
        if "configuration" not in self.state and "ninja" in self.state["completed_steps"]:
            raise AgentToolError("Completed cache lacks a configuration binding")
        self.state["configuration"] = configuration
        saved_vs = self.state.get("visual_studio")
        if saved_vs and vs and "ninja" in self.state["completed_steps"]:
            if not Path(saved_vs).is_dir() or not vs.is_dir() or not os.path.samefile(vs, saved_vs):
                raise AgentToolError("Export must use the Visual Studio installation recorded by the build")
        self.vs = vs or (Path(saved_vs) if saved_vs else None)
        self.toolchain_lock = toolchain_lock
        self.toolchain_lock_sha256 = toolchain_lock_sha256
        self.cipd_client_source = cipd_client_source or (
            ROOT / "dist/l7-r4-v8-build-cache/workspace/depot_tools/.cipd_client.exe")
        self.toolchain = None
        self.alias = self.workspace
        self.save()

    def save(self):
        self.state_file.write_text(json.dumps(self.state, indent=2) + "\n", encoding="utf-8")

    def step(self, name: str, command: list, timeout: int, cwd: Path | None = None,
             env: dict | None = None, expected: int | None = None):
        guard_depot = name not in {"map_workspace", "unmap_workspace"} and "depot_bootstrap_adapter" in self.state
        if guard_depot:
            self.verify_depot_adapter()
        log = make_log_path(ROOT, label=f"math_native_{len(self.state['logs']):03d}_{name}")
        if str(command[0]).lower().endswith((".bat", ".cmd")):
            command = [os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"),
                       "/d", "/c", *command]
        print(f"STEP={name} LOG={log}", flush=True)
        result = run_monitored(command, cwd=cwd or self.alias, log_path=log,
                               review_after=60, hard_timeout=timeout,
                               expected_max_duration=expected, env=env)
        self.state["logs"].append({"step": name, "log": log.relative_to(ROOT).as_posix(),
                                   "exit_code": result.returncode})
        self.save()
        if result.returncode:
            raise AgentToolError(f"Native build step {name} failed ({result.returncode}); log: {log}")
        if guard_depot:
            self.verify_depot_adapter()

    @contextmanager
    def short_workspace(self):
        """Use the existing D2 SUBST pattern, scoped to this build and cleaned up."""
        subst = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/subst.exe"
        occupied = ctypes.windll.kernel32.GetLogicalDrives()
        drive = next((f"{chr(65+i)}:" for i in range(25, 3, -1)
                      if not occupied & (1 << i)), None)
        if not occupied or drive is None:
            raise AgentToolError("A free temporary drive letter is required for the native build")
        alias = Path(drive + "\\")
        marker = self.workspace / "PYX-MATH-BUILD-WORKSPACE.txt"
        marker.write_text(V8_REVISION + "\n", encoding="ascii")
        mapped = False
        try:
            self.step("map_workspace", [subst, drive, self.workspace], 30, cwd=ROOT)
            mapped = os.path.samefile(alias / marker.name, marker)
            if not mapped:
                raise AgentToolError("Temporary build path does not resolve to this workspace")
            self.alias = alias
            yield
        finally:
            if not mapped and (alias / marker.name).is_file():
                mapped = os.path.samefile(alias / marker.name, marker)
            if mapped:
                self.step("unmap_workspace", [subst, drive, "/D"], 30, cwd=ROOT)
            self.alias = self.workspace

    def environment(self) -> dict:
        work = self.alias
        # The source/bootstrap tools need Windows and the selected Python/Git,
        # not the author's compiler, credentials, proxy or include/library paths.
        env = {key: os.environ[key] for key in
               ("SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "SYSTEMDRIVE",
                "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS") if key in os.environ}
        git = shutil.which("git")
        if not git:
            raise AgentToolError("The selected public-source build requires Git")
        profile, temporary = work / "build-profile", work / "build-temp"
        for path in (profile, temporary, profile / "AppData/Local", profile / "AppData/Roaming"):
            path.mkdir(parents=True, exist_ok=True)
        env.update(USERPROFILE=str(profile), HOMEDRIVE=profile.drive,
                   HOMEPATH=str(profile)[len(profile.drive):],
                   LOCALAPPDATA=str(profile / "AppData/Local"), APPDATA=str(profile / "AppData/Roaming"),
                   TEMP=str(temporary), TMP=str(temporary))
        env["PATH"] = os.pathsep.join(map(str, (work / "depot_tools", Path(sys.executable).parent,
            Path(git).parent, Path(os.environ["SystemRoot"]) / "System32")))
        env.update(DEPOT_TOOLS_WIN_TOOLCHAIN="0", DEPOT_TOOLS_UPDATE="0",
                   DEPOT_TOOLS_METRICS="0", GIT_TERMINAL_PROMPT="0",
                   GIT_CONFIG_GLOBAL=str(work / "git-global.config"),
                   GIT_CEILING_DIRECTORIES=str(self.workspace.parent),
                   CIPD_CACHE_DIR=str(work / "cipd-cache"),
                   VPYTHON_VIRTUALENV_ROOT=str(work / "vpython-envs"),
                   GYP_MSVS_VERSION="2022", GYP_MSVS_OVERRIDE_PATH=str(work / "vs-adapter"),
                   vs2022_install=str(work / "vs-adapter") if self.toolchain is not None else str(self.vs),
                   WINDOWSSDKDIR=str(work / "Windows Kits/10") + os.sep,
                   PYX_NATIVE_SDK=str(work / "Windows Kits/10"),
                   PYX_NATIVE_VS=str(work / "vs-adapter"), VSCMD_SKIP_SENDTELEMETRY="1",
                   GIT_CONFIG_NOSYSTEM="1", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                   NoDefaultCurrentDirectoryInExePath="1")
        return env

    def verify_depot_adapter(self):
        """Check exact entry points and native inputs; never repair a mismatch."""
        depot = self.alias / "depot_tools"
        for relative, expected in DEPOT_BOOTSTRAP_SOURCE_HASHES.items():
            checked_input(depot / relative, expected)
        if (depot / "cipd_client_version").read_text().strip() != DEPOT_CIPD_VERSION:
            raise AgentToolError("The native CIPD revision differs from the fixed producer pin")
        digests = (depot / "cipd_client_version.digests").read_text()
        pinned = re.findall(r"(?m)^windows-amd64\s+sha256\s+([a-f0-9]{64})$", digests)
        if pinned != [DEPOT_CIPD_SHA256]:
            raise AgentToolError("The native CIPD digest differs from the producer's platform pin")
        for name, expected in depot_bridge_bytes().items():
            path = checked_native_bootstrap_file(depot / name)
            if path.read_bytes() != expected:
                raise AgentToolError("A derived depot entry point changed; no upstream bootstrap fallback")
        checked_input(checked_native_bootstrap_file(depot / ".cipd_client.exe"), DEPOT_CIPD_SHA256)
        for relative, expected in self.state.get("depot_bootstrap_tools", {}).items():
            path = checked_native_bootstrap_file(depot / relative)
            if artifact(path) != expected:
                raise AgentToolError("A recorded native depot bootstrap tool changed")
        if "bootstrap" in self.state["completed_steps"]:
            wrapper = checked_native_bootstrap_file(depot / "python3.bat")
            if wrapper.read_text() != (depot / "bootstrap/python3.bat").read_text():
                raise AgentToolError("Generated Python entry point differs from its fixed template")
            expected_directory = str(Path(DEPOT_BOOTSTRAP_NAME) / "python3/bin")
            if (depot / "python3_bin_reldir.txt").read_text() != expected_directory:
                raise AgentToolError("Generated Python selector differs from the fixed bootstrap layout")

    def prepare_depot_adapter(self):
        """Derive three audited wrappers before any acquired bootstrap executes."""
        depot, env = self.alias / "depot_tools", self.environment()
        if capture(["git", "rev-parse", "HEAD"], depot, env) != DEPOT_REVISION:
            raise AgentToolError("Native depot bootstrap requires the fixed source checkout")
        changed = set(capture(["git", "diff", "--name-only", "HEAD", "--"], depot, env).splitlines())
        if changed - set(DEPOT_BRIDGE_PREIMAGES):
            raise AgentToolError("Unexpected tracked depot source changes before bootstrap")
        for relative, expected in DEPOT_BOOTSTRAP_SOURCE_HASHES.items():
            checked_input(depot / relative, expected)
        if (depot / ".bleeding_edge").exists() or (depot / ".cipd_client_platform").exists():
            raise AgentToolError("Unreviewed depot platform/manifest override; preserve it and stop")
        # bootstrap.py cleans old siblings. A fresh cache must have none to remove.
        for pattern in ("win_tools-*_bin", "python27*_bin", "git-*_bin", "bootstrap-*_bin"):
            if any(path.is_dir() and path.name != DEPOT_BOOTSTRAP_NAME for path in depot.glob(pattern)):
                raise AgentToolError("Preserve existing bootstrap installations; use a fresh build cache")
        description = self.cache / "description"
        description.mkdir(exist_ok=True)
        originals, derived = {}, depot_bridge_bytes()
        for name, expected in derived.items():
            path = depot / name
            original = description / ("DEPOT-ORIGINAL-" + name)
            if path.read_bytes() == expected:
                checked_input(original, DEPOT_BRIDGE_PREIMAGES[name])
            else:
                checked_input(path, DEPOT_BRIDGE_PREIMAGES[name])
                if original.exists():
                    checked_input(original, DEPOT_BRIDGE_PREIMAGES[name])
                else:
                    with original.open("xb") as stream:
                        stream.write(path.read_bytes())
                path.write_bytes(expected)
            originals[name] = artifact(original)
            preserved = description / ("DEPOT-DERIVED-" + name)
            if preserved.exists() and preserved.read_bytes() != expected:
                raise AgentToolError("Preserved depot derivation differs; use a fresh build cache")
            if not preserved.exists():
                with preserved.open("xb") as stream:
                    stream.write(expected)
        client = copy_native_cipd(self.cipd_client_source, depot / ".cipd_client.exe")
        patch = capture(["git", "diff", "--binary", "HEAD", "--", *sorted(derived)], depot, env) + "\n"
        patch_file = description / "DEPOT-ENTRYPOINTS.patch"
        if patch_file.exists() and patch_file.read_text(encoding="utf-8") != patch:
            raise AgentToolError("Preserved depot patch differs; use a fresh build cache")
        if not patch_file.exists():
            with patch_file.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(patch)
        self.state["depot_bootstrap_adapter"] = {
            "method": "Native pinned CIPD; exact three-entrypoint derivation; producer hooks retained",
            "source_revision": DEPOT_REVISION, "originals": originals,
            "derived": {name: artifact(depot / name) for name in derived},
            "patch": artifact(patch_file), "native_client": client,
            "windows_controls_modified": False,
        }
        self.save()
        self.verify_depot_adapter()

    def bootstrap_depot(self):
        self.prepare_depot_adapter()
        depot, env = self.alias / "depot_tools", self.environment()
        if "bootstrap" not in self.state["completed_steps"]:
            for name, command in depot_bootstrap_commands(depot):
                if name == "depot_python_postprocess":
                    checked_native_bootstrap_file(depot_python(depot))
                self.step(name, command, 1800, cwd=depot, env=env, expected=600)
            tools = [depot_python(depot), depot / ".cipd_bin/vpython3.exe"]
            self.state["depot_bootstrap_tools"] = {
                path.relative_to(depot).as_posix(): artifact(checked_native_bootstrap_file(path))
                for path in tools}
            self.state["completed_steps"].append("bootstrap")
            self.save()
        self.verify_depot_adapter()
        (self.cache / "description/DEPOT-BOOTSTRAP.json").write_text(json.dumps({
            "adapter": self.state["depot_bootstrap_adapter"],
            "tools": self.state["depot_bootstrap_tools"],
            "producer_inputs": {name: artifact(depot / name) for name in DEPOT_BOOTSTRAP_SOURCE_HASHES},
        }, indent=2) + "\n", encoding="utf-8")

    def verify_toolchain_inputs(self):
        # Never discover the author's installed compiler as a fallback. The
        # shared loader remains fail-closed until its actual inputs and adapter
        # have been qualified; a status string in a lock cannot authorize it.
        if self.toolchain_lock is None or self.toolchain_lock_sha256 is None:
            raise AgentToolError("A qualified isolated MSVC input lock and its reviewed SHA-256 are required")
        from tools.agent.provision_msvc_layout import load_toolchain
        toolchain = load_toolchain(self.toolchain_lock, self.toolchain_lock_sha256)
        selected = toolchain["roots"]["vs"]
        if self.vs is not None and not os.path.samefile(self.vs, selected):
            raise AgentToolError("Visual Studio path differs from the qualified isolated input root")
        self.vs, self.toolchain = selected, toolchain
        self.state["visual_studio"] = str(self.vs)
        self.state["qualified_toolchain_lock"] = artifact(self.toolchain_lock)

    def prerequisites(self):
        self.verify_toolchain_inputs()
        if shutil.disk_usage(self.workspace).free < 12 * 1024**3:
            raise AgentToolError("At least 12 GiB of free build space is required")
        current_recipe = sha256(Path(__file__))
        previous_recipe = self.state.get("recipe_sha256")
        if previous_recipe and previous_recipe != current_recipe:
            self.state.setdefault("prior_recipe_sha256", []).append(previous_recipe)
        self.state["recipe_sha256"] = current_recipe
        self.save()

    def prepare(self):
        self.prerequisites()
        env, work = self.environment(), self.alias
        (work / "git-global.config").write_text(
            "[core]\n    longpaths = true\n    autocrlf = false\n    fscache = true\n", encoding="utf-8")
        inputs = {}
        for name, specification in INPUTS.items():
            # Reuse an earlier hash-verified download if present in the SDK sub-cache.
            path = self.cache / "inputs" / name
            prior = self.cache / "sdk" / name
            if not path.exists() and prior.is_file():
                checked_input(prior, specification["sha256"])
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(prior, path)
            inputs[name] = download(path, specification)
        if "sdk_x86_x64" not in self.state["completed_steps"]:
            packages = [path for path in inputs.values() if path.suffix == ".nupkg"]
            self.state["sdk_file_count"] = extract_sdk(packages, work / "sdk")
            required = [f"Include/{SDK_LAYOUT_VERSION}/um/Windows.h",
                        f"Lib/{SDK_LAYOUT_VERSION}/um/x64/kernel32.lib",
                        f"bin/{SDK_LAYOUT_VERSION}/x64/rc.exe"]
            if any(not (work / "sdk" / name).is_file() for name in required):
                raise AgentToolError("Extracted SDK does not provide the required Windows layout")
            self.state["completed_steps"].append("sdk_x86_x64")
            self.save()
        sdk_records = verify_sdk([path for path in inputs.values() if path.suffix == ".nupkg"], work / "sdk")
        description = self.cache / "description"
        description.mkdir(exist_ok=True)
        (description / "SDK-FILE-IDENTITIES.json").write_text(
            json.dumps(sdk_records, indent=2) + "\n", encoding="utf-8")
        self.state["sdk_inventory_sha256"] = sha256(description / "SDK-FILE-IDENTITIES.json")
        debugger_records = {}
        packed_debugger = inputs["microsoft.debugging.platform.dbgeng.20260319.1511.0.nupkg"]
        with ZipFile(packed_debugger) as archive:
            for source_cpu, target_cpu in (("amd64", "x64"), ("x86", "x86")):
                for filename in ("dbghelp.dll", "dbgcore.dll"):
                    member = f"content/{source_cpu}/{filename}"
                    data = archive.read(member)
                    target = work / "sdk/Debuggers" / target_cpu / filename
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if target.exists() and target.read_bytes() != data:
                        raise AgentToolError("Unpacked debugger build input changed")
                    if not target.exists():
                        target.write_bytes(data)
                    debugger_records[f"Debuggers/{target_cpu}/{filename}"] = {
                        "package_member": member, "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest()}
        self.state["debugger_files"] = debugger_records
        self.prepare_visual_studio_adapter()
        depot = work / "depot_tools"
        if "depot" not in self.state["completed_steps"]:
            depot.mkdir(exist_ok=True)
            if not (depot / ".git").exists():
                self.step("depot_init", ["git", "init", depot], 120, env=env)
                self.step("depot_origin", ["git", "remote", "add", "origin",
                          "https://chromium.googlesource.com/chromium/tools/depot_tools.git"],
                          120, cwd=depot, env=env)
            self.step("depot_fetch", ["git", "fetch", "--depth", "1", "origin", DEPOT_REVISION],
                      1800, cwd=depot, env=env, expected=600)
            self.step("depot_checkout", ["git", "checkout", "--detach", "FETCH_HEAD"],
                      300, cwd=depot, env=env)
            if capture(["git", "rev-parse", "HEAD"], depot, env) != DEPOT_REVISION:
                raise AgentToolError("depot_tools checkout does not match the pin")
            (depot / ".disable_auto_update").write_text("")
            self.state["completed_steps"].append("depot")
            self.save()
        self.bootstrap_depot()
        if "sync" not in self.state["completed_steps"]:
            config = [{"name": "v8", "url": "https://chromium.googlesource.com/v8/v8.git",
                       "deps_file": "DEPS", "managed": False,
                       # DEPS uses relative paths. A full-path custom_deps key
                       # overrides the primary but also adds a shadow checkout.
                       # Explicit revision flags select the same primary pin
                       # without creating that unused nested dependency.
                       "custom_deps": {},
                       "custom_vars": {}}]
            (work / ".gclient").write_text("solutions = " + repr(config) + "\n", encoding="utf-8")
            self.step("gclient_sync", source_sync_command(depot),
                      5400, env=env, expected=1800)
            for folder, expected in [(work / "v8", V8_REVISION),
                                     (work / "v8/third_party/icu", ICU_REVISION)]:
                if capture(["git", "rev-parse", "HEAD"], folder, env) != expected:
                    raise AgentToolError(f"Checkout pin mismatch: {folder.name}")
            self.state["actual_repositories"] = capture(
                [depot_python(depot), "-B", depot / "gclient.py", "revinfo", "--actual"], work, env, 300)
            self.state["completed_steps"].append("sync")
            self.save()
        if "frontend" not in self.state["completed_steps"]:
            destination = work / "v8/custom_deps/mini_racer"
            prefix = "PyMiniRacer-" + FRONTEND_REVISION + "/src/v8_py_frontend/"
            files = {}
            with tarfile.open(inputs["mini-racer-source.tar.gz"], "r:gz") as archive:
                for item in archive.getmembers():
                    if not item.name.startswith(prefix) or not item.isfile():
                        continue
                    relative = safe_member(item.name[len(prefix):])
                    target = destination.joinpath(*relative.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    data = archive.extractfile(item).read()
                    target.write_bytes(data)
                    files[relative.as_posix()] = {"bytes": len(data),
                                                  "sha256": hashlib.sha256(data).hexdigest()}
            if "BUILD.gn" not in files:
                raise AgentToolError("Pinned frontend source does not provide BUILD.gn")
            self.state["frontend_files"] = files
            self.state["completed_steps"].append("frontend")
            self.save()
        self.adapt_frontend()
        print("ISOLATED_PREPARATION=PASS", flush=True)

    def adapt_frontend(self):
        patch = checked_input(ROOT / FRONTEND_PATCH_PATH, FRONTEND_PATCH_SHA256).read_bytes()
        base = {}
        prefix = "PyMiniRacer-" + FRONTEND_REVISION + "/src/v8_py_frontend/"
        with tarfile.open(self.cache / "inputs/mini-racer-source.tar.gz", "r:gz") as archive:
            for member in archive.getmembers():
                if member.isfile() and member.name.startswith(prefix):
                    base[member.name[len(prefix):]] = archive.extractfile(member).read()
        adapted = adapt_frontend_sources(base, patch)
        prior_patch = checked_input(ROOT / PRIOR_FRONTEND_PATCH_PATH, PRIOR_FRONTEND_PATCH_SHA256).read_bytes()
        prior = adapt_frontend_sources(base, prior_patch, {
            name: changes for name, changes in FRONTEND_ADAPTATIONS.items() if name != "cancelable_task_runner.cc"})
        destination = self.alias / "v8/custom_deps/mini_racer"
        current = {path.relative_to(destination).as_posix(): path.read_bytes()
                   for path in destination.rglob("*") if path.is_file()}
        if current not in (base, prior, adapted):
            raise AgentToolError("Frontend contains changes outside the pinned source and declared patch")
        for name, data in adapted.items():
            if current.get(name) != data:
                (destination / name).write_bytes(data)
        def identify(files):
            return {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                    for name, data in sorted(files.items())}
        self.state["frontend_base_files"] = identify(base)
        self.state["frontend_files"] = identify(adapted)
        previous = self.state.get("frontend_patch")
        if previous and previous["sha256"] != FRONTEND_PATCH_SHA256:
            self.state.setdefault("frontend_patch_history", []).append({**previous,
                "preserved_patch_path": PRIOR_FRONTEND_PATCH_PATH})
        self.state["frontend_patch"] = {"path": FRONTEND_PATCH_PATH, "sha256": FRONTEND_PATCH_SHA256,
                                        "base_revision": FRONTEND_REVISION,
                                        "changed_files": sorted(FRONTEND_ADAPTATIONS)}
        self.save()

    def prepare_visual_studio_adapter(self):
        """Provide explicit roots to Chromium, without SDK/VS registry discovery."""
        if self.toolchain is None:
            raise AgentToolError("The isolated adapter requires qualified toolchain inputs")
        adapter = self.alias / "vs-adapter"
        links = {
            "vs-adapter/VC/Tools": self.vs / "VC/Tools",
            "vs-adapter/VC/Redist": self.vs / "VC/Redist",
            "vs-adapter/VC/Auxiliary/VS": self.vs / "VC/Auxiliary/VS",
            "vs-adapter/DIA SDK": self.vs / "DIA SDK",
            "Windows Kits/10": self.workspace / "sdk",
        }
        for relative, source in links.items():
            if not source.is_dir():
                continue
            target = self.alias / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                self.step("toolchain_junction", [os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"),
                          "/d", "/c", "mklink", "/J", target, source], 30, cwd=ROOT)
            if not os.path.samefile(target, source):
                raise AgentToolError("Build-local toolchain junction has an unexpected target")
        auxiliary = adapter / "VC/Auxiliary/Build"
        auxiliary.mkdir(parents=True, exist_ok=True)
        for source in (self.vs / "VC/Auxiliary/Build").glob("Microsoft.VC*.default.txt"):
            shutil.copyfile(source, auxiliary / source.name)
        wrapper = adapter / "VC/vcvarsall.bat"
        wrapper.write_text(isolated_vcvars_script(self.toolchain["lock"]["msvc_toolset_version"]), encoding="ascii")
        self.state["toolchain_adapter"] = {"method": "Explicit qualified MSVC/SDK paths; workspace-only vcvars interface and junctions",
                                            "wrapper_sha256": sha256(wrapper),
                                            "sdk_layout": SDK_LAYOUT_VERSION,
                                            "host_installation_modified": False}
        self.save()

    def configure(self):
        self.prepare()
        v8 = self.alias / "v8"
        before = os_runtime_build_inputs()
        self.state["os_runtime_build_inputs"] = before
        self.save()
        self.step("gn", [v8 / "buildtools/win/gn.exe", "gen", "out/pyxcybsim", "--check",
                         "--args=" + " ".join(f"{key}={json.dumps(value)}" for key, value in GN_ARGS.items())],
                  600, cwd=v8, env=self.environment(), expected=180)
        if os_runtime_build_inputs() != before:
            raise AgentToolError("OS build runtime bytes changed during GN configuration")
        self.state["os_runtime_build_copies"] = verify_os_runtime_copies(before, v8 / "out/pyxcybsim")
        self.collect_build_description()
        self.state["completed_steps"] = list(dict.fromkeys([*self.state["completed_steps"], "gn"]))
        self.save()
        print("GN_CONFIGURATION=PASS", flush=True)

    def verify_sources(self):
        env, work = self.environment(), self.alias
        self.verify_depot_adapter()
        repositories = SOURCE_REVISIONS
        verified = {}
        for relative, expected in repositories.items():
            source = work / relative
            actual = capture(["git", "rev-parse", "HEAD"], source, env)
            dirty = capture(["git", "status", "--porcelain", "--untracked-files=no"], source, env)
            if relative == "depot_tools":
                changed = set(capture(["git", "diff", "--name-only", "HEAD", "--"], source, env).splitlines())
                if actual != expected or changed != set(DEPOT_BRIDGE_PREIMAGES):
                    raise AgentToolError("Depot source changes exceed the exact reviewed entrypoint derivation")
                verified[relative] = {"revision": actual, "tracked_status": "exact reviewed entrypoint derivation",
                    "derived": {name: artifact(source / name) for name in depot_bridge_bytes()}}
                continue
            if actual != expected or dirty:
                raise AgentToolError(f"Native source identity or tracked-file content changed: {relative}")
            verified[relative] = {"revision": actual, "tracked_status": "clean"}
        folder = work / "v8/custom_deps/mini_racer"
        actual_files = {path.relative_to(folder).as_posix():
                        {"bytes": path.stat().st_size, "sha256": sha256(path)}
                        for path in folder.rglob("*") if path.is_file()}
        if actual_files != self.state["frontend_files"]:
            raise AgentToolError("Frontend overlay differs from its pinned source archive")
        if sha256(work / "vs-adapter/VC/vcvarsall.bat") != self.state["toolchain_adapter"]["wrapper_sha256"]:
            raise AgentToolError("Build environment adapter changed after preparation")
        checked_input(ROOT / FRONTEND_PATCH_PATH, FRONTEND_PATCH_SHA256)
        self.state["verified_source_files"] = verified
        self.save()
        print("SOURCE_HEAD_AND_TRACKED_CONTENT=PASS", flush=True)

    def tool_identities(self) -> dict:
        files = {
            "clang-cl": "v8/third_party/llvm-build/Release+Asserts/bin/clang-cl.exe",
            "lld-link": "v8/third_party/llvm-build/Release+Asserts/bin/lld-link.exe",
            "gn": "v8/buildtools/win/gn.exe",
            "ninja": "v8/third_party/ninja/ninja.exe",
            "build-python": "v8/third_party/cpython3/host/bin/python3.exe",
            "resource-compiler": f"sdk/bin/{SDK_LAYOUT_VERSION}/x64/rc.exe",
            "manifest-tool": f"sdk/bin/{SDK_LAYOUT_VERSION}/x64/mt.exe",
            "rustc": "v8/third_party/rust-toolchain/bin/rustc.exe",
            "rust-version": "v8/third_party/rust-toolchain/VERSION",
        }
        result = {}
        self.verify_depot_adapter()
        result["depot-native-bootstrap"] = {
            "client": artifact(self.alias / "depot_tools/.cipd_client.exe"),
            "tools": self.state["depot_bootstrap_tools"],
            "entrypoints": {name: artifact(self.alias / "depot_tools" / name) for name in depot_bridge_bytes()},
        }
        current_runtime = os_runtime_build_inputs()
        if current_runtime != self.state.get("os_runtime_build_inputs"):
            raise AgentToolError("Declared OS build runtime inputs changed after GN configuration")
        copies = verify_os_runtime_copies(current_runtime, self.alias / "v8/out/pyxcybsim")
        if copies != self.state.get("os_runtime_build_copies"):
            raise AgentToolError("Declared OS build runtime copies changed after GN configuration")
        result["os-build-runtime-prerequisites"] = current_runtime
        for name, relative in files.items():
            path = self.alias / relative
            if not path.is_file():
                raise AgentToolError(f"Required pinned build tool is unavailable: {relative}")
            result[name] = {"path": relative, **artifact(path)}
        for path in (self.alias / "v8/third_party/llvm-build/Release+Asserts/bin").glob("*.exe"):
            result["llvm-package/" + path.name] = {
                "path": path.relative_to(self.alias).as_posix(), **artifact(path)}
        for folder in ("v8/third_party/llvm-build/Release+Asserts/bin", "v8/third_party/rust-toolchain/bin"):
            for path in sorted((self.alias / folder).iterdir()):
                if path.is_file() and path.suffix.lower() in {".exe", ".dll"}:
                    result[folder + "/" + path.name] = {"path": path.relative_to(self.alias).as_posix(), **artifact(path)}
        for path in sorted((self.alias / "v8/third_party/rust-toolchain/lib").rglob("*")):
            if path.is_file() and path.suffix.lower() in {".exe", ".dll"}:
                relative = path.relative_to(self.alias).as_posix()
                result[relative] = {"path": relative, **artifact(path)}
        for folder in ("v8/third_party/llvm-build/Release+Asserts", "v8/third_party/rust-toolchain"):
            for original in (self.alias / folder).glob(".Win_*.tar.xz"):
                hash_file = original.with_name(original.name.removesuffix(".tar.xz") + "_tar_xz_hash")
                expected = hash_file.read_text().strip()
                checked_input(original, expected)
                result[folder + "/package"] = {"path": original.relative_to(self.alias).as_posix(), **artifact(original)}
        result["archive-library-command"] = {"tool": "lld-link", "mode": "/lib",
                                             "source": "build/toolchain/win/toolchain.gni"}
        version = self.vs / "VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt"
        result["msvc-toolset"] = {**artifact(version), "version": version.read_text().strip()}
        msvc_files = {}
        for folder in (self.vs / "VC/Tools/MSVC" / version.read_text().strip() / "include",
                       self.vs / "VC/Tools/MSVC" / version.read_text().strip() / "lib/x64",
                       self.vs / "VC/Auxiliary/VS/include"):
            if folder.is_dir():
                for path in sorted(folder.rglob("*")):
                    if path.is_file():
                        msvc_files[path.relative_to(self.vs).as_posix()] = artifact(path)
        inventory = self.cache / "description/MSVC-FILE-IDENTITIES.json"
        inventory.write_text(json.dumps(msvc_files, indent=2) + "\n", encoding="utf-8")
        result["msvc-file-inventory"] = artifact(inventory)
        return result

    def collect_build_description(self):
        """Retain GN's effective configuration and the target source/license closure."""
        v8, env = self.alias / "v8", self.environment()
        gn = v8 / "buildtools/win/gn.exe"
        graph = json.loads(capture([gn, "desc", "out/pyxcybsim", "*", "--format=json"], v8, env, 120))
        target = "//custom_deps/mini_racer:mini_racer"
        if target not in graph:
            matches = [name for name in graph if name.startswith(target + "(")]
            if len(matches) != 1:
                raise AgentToolError("Could not identify the native frontend target in the GN graph")
            target = matches[0]
        selected = {}
        pending = [target]
        while pending:
            name = pending.pop()
            if name in selected:
                continue
            if name not in graph:
                raise AgentToolError(f"GN dependency target unavailable: {name}")
            selected[name] = graph[name]
            for kind in ("deps", "public_deps", "data_deps"):
                pending.extend(graph[name].get(kind, []))
        sources = sorted({source for description in selected.values()
                          for source in description.get("sources", [])})
        description_dir = self.cache / "description"
        description_dir.mkdir(exist_ok=True)
        for name, value in (("GN-TARGET-CLOSURE.json", selected), ("GN-SOURCES.json", sources)):
            (description_dir / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        effective = capture([gn, "args", "out/pyxcybsim", "--list", "--json"], v8, env, 120)
        json.loads(effective)
        (description_dir / "GN-ARGS-EFFECTIVE.json").write_text(effective + "\n", encoding="utf-8")
        licenses = collect_license_files(v8, selected)
        self.collect_supplemental_licenses()
        records = {}
        for source in sources:
            if not source.startswith("//") or source.startswith("//out/"):
                continue
            path = v8 / source[2:]
            if not path.is_file():
                raise AgentToolError(f"Declared native source input is missing: {source}")
            records[source] = artifact(path)
        (description_dir / "GN-SOURCE-IDENTITIES.json").write_text(
            json.dumps(records, indent=2) + "\n", encoding="utf-8")
        self.state["source_inventory_sha256"] = sha256(description_dir / "GN-SOURCE-IDENTITIES.json")
        components = {}
        for relative in licenses:
            if not relative.endswith("README.chromium"):
                continue
            metadata = {}
            for line in (v8 / relative).read_text(encoding="utf-8", errors="replace").splitlines():
                key, separator, value = line.partition(":")
                if separator and key in {"Name", "URL", "Version", "Revision", "License", "License File", "Shipped", "Security Critical"}:
                    metadata[key] = value.strip()
            prefix = "//" + PurePosixPath(relative).parent.as_posix() + ":"
            labels = [label for label in selected if label.startswith(prefix)]
            components[relative] = {"metadata": metadata, "gn_targets": labels,
                "target_roles": {label: "host-build-tool" if "_for_rust_host_build_tools" in label else "runtime-or-shared-build-input"
                                 for label in labels}}
        rust_packages = {}
        for label, description in selected.items():
            if description.get("type") not in {"rust_library", "rust_proc_macro"}:
                continue
            for source in description.get("sources", []):
                if not source.startswith("//"):
                    continue
                for parent in (v8 / source[2:]).parents:
                    if not parent.is_relative_to(v8):
                        break
                    cargo = parent / "Cargo.toml"
                    if cargo.is_file():
                        package = tomllib.loads(cargo.read_text(encoding="utf-8")).get("package", {})
                        if "name" in package:
                            key = cargo.relative_to(v8).as_posix()
                            record = rust_packages.setdefault(key, {"package": package, "input": artifact(cargo), "gn_targets": []})
                            if label not in record["gn_targets"]:
                                record["gn_targets"].append(label)
                            break
                break
        (description_dir / "GN-THIRD-PARTY-COMPONENTS.json").write_text(json.dumps({
            "scope": "GN-declared transitive inputs, with host and runtime labels separated; not a linked-member assertion",
            "readme_chromium": components, "rust_cargo_packages": rust_packages,
            "rust_snapshot": (v8 / "third_party/rust-toolchain/VERSION").read_text()}, indent=2) + "\n", encoding="utf-8")
        self.state["gn_target"] = target
        self.state["gn_source_count"] = len(sources)
        self.state["license_files"] = dict(sorted(licenses.items()))
        print(f"GN_SOURCE_FILES={len(sources)} LICENSE_RECORDS={len(licenses)}", flush=True)

    def collect_supplemental_licenses(self):
        description_dir = self.cache / "description"
        entries = {"Chromium-LICENSE.txt": (CHROMIUM_LICENSE_INPUT,
                    "Root Chromium BSD license inherited by the PartitionAlloc source subtree")}
        entries.update({"LLVM-" + name: (specification,
            "LLVM compiler-rt builtins retained by the native DLL; base subtree is unchanged by the two producer cherry-picks")
            for name, specification in LLVM_LICENSE_INPUTS.items()})
        records = {}
        for name, (specification, purpose) in entries.items():
            encoded = download(self.cache / "inputs" / (name + ".b64"), specification)
            target = description_dir / name
            target.write_bytes(base64.b64decode(encoded.read_bytes().strip(), validate=True))
            records["supplemental/" + name] = {"description_file": name, **artifact(target),
                                               "origin": specification, "purpose": purpose}
        self.state["supplemental_license_files"] = records
        self.save()

    def verify_build_local_sdk(self):
        # The selected SDK is a verified build-local copy, not the shared
        # provisioner's separate SDK root. Revalidate the actual files used.
        packages = [checked_input(self.cache / "inputs" / name, record["sha256"])
                    for name, record in INPUTS.items() if name.endswith(".nupkg")]
        sdk_inventory = checked_input(self.cache / "description/SDK-FILE-IDENTITIES.json",
                                      self.state["sdk_inventory_sha256"])
        if verify_sdk(packages, self.alias / "sdk") != json.loads(sdk_inventory.read_text(encoding="utf-8")):
            raise AgentToolError("The actual build-local SDK differs from its fixed package inputs")
        for relative, record in self.state["debugger_files"].items():
            if artifact(checked_input(self.alias / "sdk" / relative, record["sha256"])) != {
                    "file": Path(relative).name, "bytes": record["bytes"], "sha256": record["sha256"]}:
                raise AgentToolError("A fixed debugger build input changed")

    def verify_source_inventory(self):
        inventory = checked_input(self.cache / "description/GN-SOURCE-IDENTITIES.json",
                                  self.state["source_inventory_sha256"])
        records = json.loads(inventory.read_text(encoding="utf-8"))
        for source, expected in records.items():
            path = self.alias / "v8" / source.removeprefix("//")
            if artifact(checked_input(path, expected["sha256"])) != expected:
                raise AgentToolError(f"Declared native source input changed: {source}")
        print(f"GN_SOURCE_INPUT_IDENTITIES=PASS FILES={len(records)}", flush=True)

    def resolve_pdb_vs_tools_library(self, original: str) -> Path:
        """Undo only the qualified VC/Tools adapter's synthetic PDB prefix."""
        prefix = "o:\\vs-adapter\\vc\\tools\\"
        if self.toolchain is None or not original.lower().startswith(prefix):
            raise AgentToolError("PDB VC/Tools normalization requires the qualified adapter prefix")
        suffix = PureWindowsPath(original[len(prefix):])
        if (suffix.drive or suffix.root or ".." in suffix.parts
                or any(":" in part for part in suffix.parts) or suffix.suffix.lower() != ".lib"):
            raise AgentToolError("Invalid PDB VC/Tools library suffix")
        adapter = self.alias / "vs-adapter/VC/Tools"
        qualified = self.vs / "VC/Tools"
        if (not adapter.is_dir() or not qualified.is_dir()
                or not os.path.samefile(adapter, qualified)):
            raise AgentToolError("PDB VC/Tools adapter differs from the qualified input root")
        path = adapter.joinpath(*suffix.parts).resolve()
        if not path.is_relative_to(qualified.resolve()):
            raise AgentToolError("PDB VC/Tools library escapes the qualified input root")
        return path

    def collect_link_libraries(self):
        built = self.alias / "v8/out/pyxcybsim"
        pdb = built / "mini_racer.dll.pdb"
        reader = self.alias / "v8/third_party/llvm-build/Release+Asserts/bin/llvm-pdbutil.exe"
        if not pdb.is_file():
            raise AgentToolError("Final native PDB is required for linked-member correspondence")
        self.step("pdb_link_contributions", [reader, "dump", "--modules", "--section-contribs", pdb],
                  180, cwd=built)
        log = ROOT / self.state["logs"][-1]["log"]
        modules = parse_pdb_contributions(log.read_text(encoding="utf-8", errors="replace"))
        if not modules:
            raise AgentToolError("Final PDB did not expose compiland provenance")
        libraries, unresolved, resolved_origins = {}, [], {}
        for index, module in modules.items():
            original = module["object_or_library"]
            if not original or not original.lower().endswith(".lib"):
                continue
            path = Path(original)
            if original.lower().startswith("o:\\fake\\prefix\\"):
                path = built / original[len("o:\\fake\\prefix\\"):]
            elif original.lower().startswith("o:\\windows kits\\10\\"):
                path = self.alias / "sdk" / original[len("o:\\windows kits\\10\\"):]
            elif original.lower().startswith("o:\\third_party\\llvm-build\\"):
                path = self.alias / "v8" / original[len("o:\\"):]
            elif original.lower().startswith("o:\\vs-adapter\\vc\\tools\\"):
                path = self.resolve_pdb_vs_tools_library(original)
            path = path.resolve()
            if not path.is_file():
                unresolved.append({"module": index, "member": module["member"], "library": original})
                continue
            if path in resolved_origins:
                relative, origin = resolved_origins[path]
            elif path.is_relative_to(self.vs.resolve()):
                relative = "visual-studio/" + path.relative_to(self.vs.resolve()).as_posix()
                origin = {"kind": "Microsoft Visual Studio Build Tools", "msvc_toolset":
                    self.state["build_tool_identities"]["msvc-toolset"]["version"]}
            elif path.is_relative_to((self.alias / "sdk").resolve()):
                relative = "sdk/" + path.relative_to((self.alias / "sdk").resolve()).as_posix()
                origin = {"kind": "Microsoft Windows SDK NuGet", "package_version": SDK_PACKAGE_VERSION}
            elif path.is_relative_to(built.resolve()):
                relative = "build/" + path.relative_to(built.resolve()).as_posix()
                origin = {"kind": "Build-generated archive", "source_pins": self.state["source_pins"]}
            elif path.is_relative_to((self.alias / "v8/third_party/llvm-build/Release+Asserts").resolve()):
                package_root = self.alias / "v8/third_party/llvm-build/Release+Asserts"
                member_name = path.relative_to(package_root.resolve()).as_posix()
                packages = list(package_root.glob(".Win_*.tar.xz"))
                if len(packages) != 1:
                    raise AgentToolError("Cannot identify the exact LLVM runtime package")
                with tarfile.open(packages[0], "r:xz") as archive:
                    members = {entry.name.removeprefix("./"): entry for entry in archive.getmembers() if entry.isfile()}
                    if member_name not in members:
                        raise AgentToolError("LLVM runtime library is absent from its pinned package")
                    packaged = archive.extractfile(members[member_name]).read()
                if hashlib.sha256(packaged).hexdigest() != sha256(path):
                    raise AgentToolError("Linked LLVM runtime library differs from its pinned package")
                relative = "llvm-package/" + member_name
                origin = {"kind": "Chromium LLVM compiler-rt builtins", "package": artifact(packages[0]),
                          "package_member": member_name, "matches_package_member": True,
                          "source_base_revision": LLVM_BASE_REVISION,
                          "producer_recipe_revision": "47fbf574c4f14e7288da3e51ff6eca0990183377",
                          "producer_cherry_picks_outside_compiler_rt": [
                              "061865f32607cd064ab944407cc863186702d6f1", "b8007a8e4020b8bca2b12e941660e10bf5bf6716"],
                          "reported_synthetic_compiler_revision": LLVM_REPORTED_REVISION,
                          "source_claim_limit": "Official package identity and declared source recipe; no independent compiler-rt byte rebuild"}
            else:
                unresolved.append({"module": index, "member": module["member"], "library": original})
                continue
            resolved_origins[path] = relative, origin
            if relative not in libraries:
                libraries[relative] = {"origin": origin, "input": artifact(path),
                    "pdb_modules": [], "members_with_final_contributions": []}
            record = libraries[relative]
            record["pdb_modules"].append({"module": index, "member": module["member"]})
            if module["contributions"]:
                record["members_with_final_contributions"].append({"module": index,
                    "member": module["member"], "contributions": module["contributions"]})
        if unresolved:
            raise AgentToolError(f"Unresolved final PDB library provenance: {unresolved[:3]}")
        result = {"schema": "pyxcybsim.native-link-library-provenance.v1",
                  "scope": "Static PDB compiland provenance and positive contributions to final PE sections; archive names alone do not assert all members are retained",
                  "byte_count_limit": "Contributions can overlap under identical COMDAT folding and must not be summed as distinct physical bytes",
                  "debug_path_normalization": {"o:/fake/prefix/": "build-output/", "o:/Windows Kits/10/": "isolated-sdk/",
                                               "o:/vs-adapter/VC/Tools/": "qualified-visual-studio/VC/Tools/"},
                  "pdb": artifact(pdb), "reader": artifact(reader),
                  "trace": {"log": log.relative_to(ROOT).as_posix(), **artifact(log)},
                  "module_count": len(modules), "libraries": libraries,
                  "microsoft_build_inputs_not_redistributed": True}
        output = self.cache / "description/LINK-LIBRARY-PROVENANCE.json"
        output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        response = built / "mini_racer.dll.rsp"
        if not response.is_file():
            raise AgentToolError("Final native link response file is unavailable")
        direct_files, library_names = {}, []
        for token in re.findall(r'"[^"]*"|\S+', response.read_text(encoding="utf-8")):
            name = token.strip('"')
            if name.startswith("/") or not name.lower().endswith((".obj", ".o", ".rlib", ".lib")):
                continue
            path = built / name
            if path.is_file():
                direct_files[name.replace("\\", "/")] = artifact(path)
            elif Path(name).name == name and name.lower().endswith(".lib"):
                library_names.append(name)
            else:
                raise AgentToolError(f"Explicit link input is unavailable: {name}")
        inventory = {"scope": "Explicit response-file inputs; bare library names are specified, while actual PDB-resolved archives and retained members are recorded separately",
                     "response_file": artifact(response), "specified_input_files": direct_files,
                     "specified_bare_library_names": sorted(set(library_names)),
                     "resolved_archive_provenance": "LINK-LIBRARY-PROVENANCE.json"}
        (self.cache / "description/LINK-INPUT-IDENTITIES.json").write_text(
            json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
        print(f"PDB_LINKED_LIBRARY_PROVENANCE=PASS LIBRARIES={len(libraries)}", flush=True)

    def build(self):
        self.configure()
        self.verify_toolchain_inputs()
        self.verify_sources()
        self.verify_build_local_sdk()
        self.verify_source_inventory()
        self.state["build_recipe_sha256"] = sha256(Path(__file__))
        recipe_snapshot = self.cache / "description" / ("BUILD-RECIPE-" + self.state["build_recipe_sha256"] + ".py")
        shutil.copyfile(Path(__file__), recipe_snapshot)
        self.state["build_tool_identities"] = self.tool_identities()
        self.save()
        v8 = self.alias / "v8"
        self.step("ninja", [v8 / "third_party/ninja/ninja.exe", "-v", "-C", "out/pyxcybsim",
                            "-d", "keeprsp", "-j", str(self.jobs), "custom_deps/mini_racer"],
                  10800, cwd=v8, env=self.environment(), expected=7200)
        self.state["built_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        built = self.alias / "v8/out/pyxcybsim"
        self.state["build_artifact_identities"] = {name: artifact(built / name) for name in ("mini_racer.dll", "icudtl.dat")}
        self.state["completed_steps"] = list(dict.fromkeys([*self.state["completed_steps"], "ninja"]))
        self.save()
        self.export()

    def export(self):
        # Also applies to standalone --phase export: a saved state file is
        # not authority for the complete current toolchain input tree.
        self.verify_toolchain_inputs()
        if "ninja" not in self.state["completed_steps"]:
            raise AgentToolError("No successful native build is recorded")
        self.verify_sources()
        self.verify_build_local_sdk()
        self.verify_source_inventory()
        if self.tool_identities() != self.state["build_tool_identities"]:
            raise AgentToolError("Build tool bytes changed during the native build")
        self.collect_supplemental_licenses()
        if self.output.exists():
            raise AgentToolError("Select a new overlay output directory; existing output is preserved")
        built = self.alias / "v8/out/pyxcybsim"
        expected = [built / name for name in ("mini_racer.dll", "icudtl.dat")]
        if any(not path.is_file() for path in expected):
            raise AgentToolError("Build did not produce both native overlay files")
        if sha256(expected[1]) != sha256(self.alias / "v8/third_party/icu/common/icudtl.dat"):
            raise AgentToolError("Built ICU data does not match the pinned source blob")
        if {path.name: artifact(path) for path in expected} != self.state["build_artifact_identities"]:
            raise AgentToolError("Native build artifact bytes changed before export")
        self.collect_link_libraries()
        self.output.mkdir(parents=True)
        for path in expected:
            shutil.copyfile(path, self.output / path.name)
        for file in (self.cache / "description").iterdir():
            shutil.copyfile(file, self.output / file.name)
        commands = capture([self.alias / "v8/third_party/ninja/ninja.exe", "-C", built,
                            "-t", "commands", "custom_deps/mini_racer"],
                           self.alias / "v8", self.environment(), 120)
        (self.output / "COMPILER-COMMANDS.txt").write_text(commands + "\n", encoding="utf-8")
        response = built / "mini_racer.dll.rsp"
        if not response.is_file():
            raise AgentToolError("Final link response file was not retained")
        shutil.copyfile(response, self.output / "mini_racer.dll.rsp")
        shutil.copyfile(self.alias / "vs-adapter/VC/vcvarsall.bat", self.output / "TOOLCHAIN-ADAPTER.cmd")
        license_records = {}
        for relative, expected_license in self.state["license_files"].items():
            source = self.alias / "v8" / relative
            checked_input(source, expected_license["sha256"])
            target = self.output / "licenses" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            license_records[("licenses/" + relative)] = artifact(target)
        for relative, entry in self.state["supplemental_license_files"].items():
            source = checked_input(self.cache / "description" / entry["description_file"], entry["sha256"])
            target = self.output / "licenses" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            license_records["licenses/" + relative] = artifact(target)
        with tarfile.open(self.cache / "inputs/mini-racer-source.tar.gz", "r:gz") as archive:
            name = "PyMiniRacer-" + FRONTEND_REVISION + "/LICENSE"
            frontend_license = archive.extractfile(name).read()
        target = self.output / "licenses/frontend-mini-racer/LICENSE"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(frontend_license)
        license_records["licenses/frontend-mini-racer/LICENSE"] = artifact(target)
        shutil.copyfile(checked_input(ROOT / FRONTEND_PATCH_PATH, FRONTEND_PATCH_SHA256),
                        self.output / "FRONTEND-COMPATIBILITY.patch")
        compiler = self.alias / "v8/third_party/llvm-build/Release+Asserts/bin/clang-cl.exe"
        record = {"schema": "pyxcybsim.math-native-build.v1",
                  "frontend": {"distribution": "mini-racer", "version": "0.14.1",
                               "source_revision": FRONTEND_REVISION, "files": self.state["frontend_files"],
                               "base_files": self.state["frontend_base_files"],
                               "source_modifications": [self.state["frontend_patch"]],
                               "prior_source_modifications": self.state.get("frontend_patch_history", [])},
                  "v8": {"version": V8_VERSION, "revision": V8_REVISION},
                  "icu": {"version": ICU_VERSION, "revision": ICU_REVISION},
                  "depot_tools_revision": DEPOT_REVISION, "gn_args": GN_ARGS,
                  "source_repositories": self.state["actual_repositories"], "build_inputs": INPUTS,
                  "verified_source_files": self.state["verified_source_files"],
                  "source_inventory_sha256": self.state["source_inventory_sha256"],
                  "configuration": self.state["configuration"],
                  "sdk_inventory_sha256": self.state["sdk_inventory_sha256"],
                  "windows_sdk_package_version": SDK_PACKAGE_VERSION,
                  "visual_studio_prerequisite": "Qualified isolated MSVC 14.44 inputs; no host Visual Studio discovery",
                  "toolchain_adapter": self.state["toolchain_adapter"],
                  "debugger_build_inputs": self.state["debugger_files"],
                  "os_runtime_build_inputs": self.state["os_runtime_build_inputs"],
                  "os_runtime_build_copies": self.state["os_runtime_build_copies"],
                  "os_runtime_disposition": "Build-only OS prerequisites and stock CopyDlls output; excluded from runtime overlay. Not compiler/static-library source inputs or a redistribution claim.",
                  "qualified_toolchain_lock": self.state["qualified_toolchain_lock"],
                  "build_tool_identities": self.state["build_tool_identities"],
                  "compiler": {**artifact(compiler), "version": capture([compiler, "--version"], built, self.environment())},
                  "recipe": {"path": "tools/agent/build_math_native.py", "sha256": sha256(Path(__file__))},
                  "build_recipe_sha256": self.state["build_recipe_sha256"],
                  "export_recipe_sha256": sha256(Path(__file__)),
                  "metadata_only_export_after_build": self.state["build_recipe_sha256"] != sha256(Path(__file__)),
                  "prior_recipe_sha256": self.state.get("prior_recipe_sha256", []),
                  "frontend_cache_transition": self.state.get("frontend_cache_transition"),
                  "frontend_cache_transition_history": self.state.get("frontend_cache_transition_history", []),
                  "build_steps": self.state["logs"],
                  "supplemental_license_inputs": self.state["supplemental_license_files"],
                  "license_files": license_records,
                  "gn_source_count": self.state["gn_source_count"],
                  "built_utc": self.state["built_utc"],
                  "artifacts": {path.name: artifact(self.output / path.name) for path in expected},
                  "qualification": "BUILD ONLY; exact overlay acceptance remains required",
                  "reproducibility": "No independent-build byte reproducibility claim"}
        (self.output / "BUILD-PROVENANCE.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        proposal = {"schema": "pyxcybsim.math-native-runtime.v1", "v8": record["v8"], "icu": record["icu"],
                    "build_provenance_sha256": sha256(self.output / "BUILD-PROVENANCE.json"),
                    "files": {name: {key: entry[key] for key in ("bytes", "sha256")}
                              for name, entry in {**record["artifacts"], **record["license_files"]}.items()}}
        (self.output / "RUNTIME-LOCK-PROPOSAL.json").write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
        print(f"NATIVE_OVERLAY={self.output}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "dist/l7-r4-v8-build-cache-v3")
    parser.add_argument("--out", type=Path, default=ROOT / "dist/r4math-v3")
    parser.add_argument("--phase", choices=("prepare", "configure", "build", "export"), default="build")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    parser.add_argument("--visual-studio", type=Path)
    parser.add_argument("--toolchain-lock", type=Path)
    parser.add_argument("--toolchain-lock-sha256")
    parser.add_argument("--cipd-client-source", type=Path,
                        help="Existing producer-pinned native CIPD input; no download or bootstrap fallback.")
    args = parser.parse_args(argv)
    if sys.platform != "win32":
        parser.error("The selected native build is for Windows x64")
    try:
        builder = Builder(args.cache.resolve(), args.out.resolve(), args.jobs, args.visual_studio,
                          args.toolchain_lock, args.toolchain_lock_sha256, args.cipd_client_source)
        with builder.short_workspace():
            {"prepare": builder.prepare, "configure": builder.configure,
             "build": builder.build, "export": builder.export}[args.phase]()
    except (AgentToolError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"ERROR={error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

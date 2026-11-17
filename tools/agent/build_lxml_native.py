"""Prepare/build the fixed lxml source unit in an isolated Windows cache.

The tool owns only its fresh build cache and export directory. It never changes
an installed package, the shared Conda environment, or a release candidate.
Native execution requires the independently qualified shared toolchain loader;
catalog status strings and a self-declared receipt cannot authorize a build.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import stat
import sys
import time
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.agent._common import AgentToolError, make_log_path, run_monitored  # noqa: E402

FRONTEND = {
    "version": "6.1.3",
    "revision": "f9e4999ef79e1caa369f84cece0bdaf19a1ef550",
    "original_wheel_sha256": "3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c",
}
BASE_LIBXML2_REVISION = "bb84678855e3407fc88180295c992f9c984e28e0"
CORRECTIVE_COMMITS = (
    "0ac252b81aac3e6b6da97389881d58e83f980b28",
    "00d8c6159c1bdaf6d0a9f83332279b6a47ab0aba",
    "29e9cccabd8490b131297154e7bfeb2681c0f643",
    "b5c2d3582cf736e6d95278cde58863bd0d8e8ff4",
    "7171e72d9dc79da3392ac3cce125aad19333446e",
    "fb3d350900b83b2bd4356e8baed2b067a89c87f0",
    "c8797dc3b7964fabdb94d0b3176afb461afbd40b",
)
ARTIFACT_NAMES = ("etree.cp312-win_amd64.pyd", "objectify.cp312-win_amd64.pyd")
# Exact member of the fixed producer source archive. The connector's earlier
# text receipt appends one LF and is preserved as separate historical evidence.
PRODUCER_PATCH_SHA256 = "bcdef004ed4e1d2bf7569e2ba16236dd6b9e37b2658647626b9f7aba40a5b4bb"
FIXTURE_PATCH = "packaging/patches/lxml-libiconv-relink-fixture.patch"
FIXTURE_PATCH_SHA256 = "9eea042e61b8edf8d17777def46c565b538f728fa078705914cc53fe62bd6d70"
ASSET_FILES = {
    "includes/libxslt/xsltInternals.h": {
        "bytes": 58247,
        "sha256": "69eef29dc76fd24c572a181d3a6fd11d40fac90b677c81061a3ffecebfe0e3f0",
    },
}
SECURITY_PATCHES = (
    {
        "name": "libxslt_security", "component": "libxslt",
        "path": "packaging/patches/libxslt-1.1.45-security.patch",
        "bytes": 22531, "sha256": "81264535d866aece637cfbe96ba1844ddce298672d60426dd3c33ba0b78efe36",
        "base_revision": "c0076eaa6e0d1f99e01107e8db225a308eb1e543",
        "upstream_commits": [
            "abf266b28588e4533242ca562ecb4be778d3e246",
            "cd30fc3317627618d206710777b7e9909d171af7",
            "f022d55a424e6b5727681af0002b9e185b3b808b",
            "8005fbd4ba5355dc88df069fd99bf76e3fd2b525",
            "61cab3f77203671e09402e68738aa217632aed8d",
        ],
        "cves": ["CVE-2025-10911", "CVE-2026-9947", "CVE-2026-11196",
                 "CVE-2026-87636", "CVE-2026-125350"],
        "adaptations": [
            "0006 contexts use the exact non-refactored GNOME 1.1.45 definition; changed code is unchanged",
            "Public xsltReleaseRVT wrapper sets list->RVT = RVT before forwarding",
        ],
    },
    {
        "name": "zlib_gzwrite", "component": "zlib",
        "path": "packaging/patches/zlib-1.3.2-gzwrite.patch",
        "bytes": 401, "sha256": "4e69433578dfdb9044b399b7cfc8332fce66f6c001d4ab0dd276bd5408d0424d",
        "base_revision": "0089522e62e6b5d4950e62bd20f0cb06a9288413",
        "upstream_commits": ["df84af25dc1942490e1d1c899a07619152a46148"],
        "cves": ["CVE-2026-85091"],
        "adaptations": ["Only the two upstream gz_write error-path state assignments; retain zlib 1.3.2 API"],
    },
)
SECURITY_SOURCE_FILES = {
    "libxslt": {
        "libxslt/attributes.c": {
            "before_sha256": "461a22088c4793a12619ec9f48709b9f4f1db69dd256e00c3431290fa367a9cc",
            "after_sha256": "7ac1d8e0abb17de2277ed27ea61c34aac3df718fc72b034ab0254a53fd60f97b"
        },
        "libxslt/functions.c": {
            "before_sha256": "607457ca3591f2df8b9fa002fee4c5ff31850d19a8034219a282744a5cac3afa",
            "after_sha256": "a55425f967683fae93b6118607215bedd62647cf110daea0801bc5ebfb0a3860"
        },
        "libxslt/pattern.c": {
            "before_sha256": "68791b0c8ed5caeb3f0041fb31baf0c3fbc7b2c6ecd32c7e75cc51276b55228a",
            "after_sha256": "2de1355e604497c37b923a61cab86b77b4636092d74e0d318b7fa72d62504ed4"
        },
        "libxslt/transform.c": {
            "before_sha256": "635bdee679d614c515dcb6aaacb3da23ebe9c65c31b4a371ec7746bdbfc87a04",
            "after_sha256": "2e1847aaa8e04f7b032007e5642294466c0c0af9a787660f25cab54906124fe7"
        },
        "libxslt/variables.c": {
            "before_sha256": "afa8bec96d9c436608f0dd59e6a6ce596c2d87a99e037b7bd8f8746698b59589",
            "after_sha256": "c2e33bc76b71107c8493290e8af596c5d795a6638795574c6eb18e4e71aeb9de"
        },
        "libxslt/xslt.c": {
            "before_sha256": "771862e6fe5fff6693a225a7b4c2e26d7a82edab10575a49dac3e42657c3381c",
            "after_sha256": "359c1e13034eb6d62f2108599221d41ad3cdcef3681b305d5e08821c35c745ee"
        },
        "libxslt/xsltInternals.h": {
            "before_sha256": "d846c42989a7619ab41e31a750c025a6a9ea649bab457ce396093926cd5661a6",
            "after_sha256": "69eef29dc76fd24c572a181d3a6fd11d40fac90b677c81061a3ffecebfe0e3f0"
        }
    },
    "zlib": {
        "gzwrite.c": {
            "before_sha256": "2ce783294c688330c716bfe106f43167d3dae5be84994176bc304d205d4f5b04",
            "after_sha256": "31d0da140edf382b82b13e2d87a22f59e158d9014ee026459e01cf437d0ab07d"
        }
    }
}


@dataclass(frozen=True)
class Source:
    name: str
    revision: str
    filename: str
    bytes: int
    sha256: str


SOURCES = (
    Source("lxml", FRONTEND["revision"], "lxml-6.1.3-source-f9e4999.zip", 1139951,
           "6f7bc37ece16d974a82c9802b86658e1205f719ab7652d09fd7d984e8d0a6760"),
    Source("producer", "4e8ae01f61145dc823ce2ae1d79f06241b7b46de", "winlibs-producer-2026.05.17-4e8ae01.zip", 7942,
           "748ad9bf827f917ca51409b3b58d4d7f36cd340fa6c009d0eb8e714e5423453b"),
    Source("libxml2", CORRECTIVE_COMMITS[-1], "libxml2-2.11.9-c8797dc3.zip", 5646034,
           "e5a678d9d1bbd6b8e6b491fc99462c0971f7bb99ffd7258e9a9050a4d8906b19"),
    Source("libxslt", "c0076eaa6e0d1f99e01107e8db225a308eb1e543", "libxslt-1.1.45-c0076eaa.zip", 3582536,
           "4963f429135e6c8788bd8d5e9edfcb4c233a182964759463bd50e5f2e45ebbf9"),
    Source("libiconv", "880a1fa8b5581e37e136a7b051947d3ea39097b6", "GNU-libiconv-1.17.1-880a1fa8.zip", 6134141,
           "4874ba454fa790d9696ce9fa7543f52b25b6d44319568fbaa598af1848c4631a"),
    Source("zlib", "0089522e62e6b5d4950e62bd20f0cb06a9288413", "zlib-1.3.2-0089522e.zip", 1681037,
           "8412648b839e8357ba8e548049914ccba86a99d4f33ab1223599f1001181c568"),
)


BUILD_WHEELS = {
    "cython-3.2.9-cp312-cp312-win_amd64.whl": {"bytes": 2778077,
        "sha256": "4b1fd5a9c03f72a18618668a8e90d569442ed742f910e3ad003dcc9348e9598b"},
    "setuptools-84.2.1-py3-none-any.whl": {"bytes": 876263,
        "sha256": "ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2"},
    "wheel-0.48.0-py3-none-any.whl": {"bytes": 33320,
        "sha256": "3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab"},
    "build-1.5.0-py3-none-any.whl": {"bytes": 26018,
        "sha256": "13f3eecb844759ab66efec90ca17639bbf14dc06cb2fdf37a9010322d9c50a6f"},
    "packaging-26.3-py3-none-any.whl": {"bytes": 129956,
        "sha256": "d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c"},
    "pyproject_hooks-1.2.0-py3-none-any.whl": {"bytes": 10216,
        "sha256": "9e5c6bfa8dcc30091c74b0cf803c81fdd29d94f01992a7707bc97babb1141913"},
    "colorama-0.4.6-py2.py3-none-any.whl": {"bytes": 25335,
        "sha256": "4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6"},
}
BUILD_PYTHON_PROBE = '''import importlib, importlib.metadata, json, os, pathlib, sys
assert sys.version_info[:3] == (3, 12, 16), "Build Python must be CPython 3.12.16"
assert os.path.samefile(sys.base_prefix, sys.argv[1]), "Unexpected base Python origin"
assert sys.prefix != sys.base_prefix, "Build dependencies require the owned venv"
versions = {"Cython":"3.2.9", "setuptools":"84.2.1", "wheel":"0.48.0", "build":"1.5.0", "packaging":"26.3", "pyproject_hooks":"1.2.0", "colorama":"0.4.6"}
origins = {}
for name, version in versions.items():
    assert importlib.metadata.version(name) == version, "Unexpected build dependency version"
    path = pathlib.Path(importlib.import_module(name).__file__).resolve()
    assert path.is_relative_to(pathlib.Path(sys.prefix).resolve()), "Build import escaped the owned venv"
    origins[name] = str(path)
print(json.dumps({"python": sys.version, "executable": sys.executable, "versions": versions, "origins": origins}))
'''


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def artifact(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise AgentToolError(f"Expected a regular file: {path.name}")
    return {"bytes": path.stat().st_size, "sha256": sha256(path)}


def verify_file(path: Path, expected: dict) -> None:
    if artifact(path) != {"bytes": expected["bytes"], "sha256": expected["sha256"]}:
        raise AgentToolError(f"Input identity differs: {path.name}")


def relative_path(value: str) -> Path:
    value = value.replace("\\", "/")
    parts = value.split("/")
    if (not value or PureWindowsPath(value).drive or PurePosixPath(value).is_absolute()
            or any(part in ("", ".", "..") or ":" in part or "\x00" in part
                   or part.endswith((".", " ")) or re.fullmatch(
                       r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part)
                   for part in parts)):
        raise AgentToolError("Expected a contained relative input path.")
    return Path(*parts)


def extract_source(archive: Path, destination: Path) -> None:
    """Extract one source root, rejecting aliases, links and escaping members."""
    if destination.exists():
        raise AgentToolError("Source extraction requires a fresh destination.")
    with ZipFile(archive) as source:
        entries = source.infolist()
        if len(entries) > 20000 or sum(item.file_size for item in entries) > 250_000_000:
            raise AgentToolError("Source archive exceeds the bounded extraction size.")
        seen: set[str] = set()
        roots: set[str] = set()
        files = []
        for item in entries:
            member = relative_path(item.filename.rstrip("/"))
            roots.add(member.parts[0])
            mode = item.external_attr >> 16
            if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise AgentToolError("Source archive contains a nonregular member.")
            key = member.as_posix().casefold()
            if key in seen:
                raise AgentToolError("Source archive contains a Windows path alias.")
            seen.add(key)
            if not item.is_dir():
                if len(member.parts) < 2:
                    raise AgentToolError("Source member has no enclosing source root.")
                files.append((item, Path(*member.parts[1:])))
        if len(roots) != 1:
            raise AgentToolError("Source archive must contain exactly one root.")
        destination.mkdir(parents=True)
        for item, relative in files:
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(item) as stream, target.open("xb") as result:
                shutil.copyfileobj(stream, result)


def tree_inventory(root: Path) -> dict:
    records = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or path.is_junction():
            raise AgentToolError("Source/build inputs may not contain a link.")
        if path.is_file():
            records[path.relative_to(root).as_posix()] = artifact(path)
    return records


def wheel_extensions(wheel: Path) -> dict[str, bytes]:
    """The export replaces exactly two extensions and keeps upstream helpers."""
    selected = {}
    with ZipFile(wheel) as source:
        for name in ARTIFACT_NAMES:
            matches = [item for item in source.infolist() if item.filename == "lxml/" + name]
            if len(matches) != 1:
                raise AgentToolError(f"Missing or ambiguous replacement extension: {name}")
            selected[name] = source.read(matches[0])
    return selected


def runtime_lock(provenance: dict, provenance_sha256: str) -> dict:
    if set(provenance["artifacts"]) != set(ARTIFACT_NAMES):
        raise AgentToolError("Only the two reviewed lxml extensions may be exported.")
    if provenance.get("qualification_fixture") is not False:
        raise AgentToolError("A candidate runtime lock requires qualification_fixture explicitly false.")
    if provenance.get("asset_files") != ASSET_FILES:
        raise AgentToolError("The exact matching xsltInternals.h asset is required; extras are not allowed.")
    file_sets = [provenance["artifacts"], provenance["asset_files"], provenance["license_files"]]
    if len(set().union(*file_sets)) != sum(len(records) for records in file_sets):
        raise AgentToolError("Native, asset and license file inventories must not overlap.")
    return {
        "schema": "pyxcybsim.lxml-native-runtime.v1",
        "frontend": provenance["frontend"],
        "components": provenance["components"],
        "build_provenance_sha256": provenance_sha256,
        "files": {key: {"bytes": value["bytes"], "sha256": value["sha256"]}
                  for records in file_sets for key, value in records.items()},
    }


def build_environment(toolchain: dict, cache: Path) -> dict[str, str]:
    """Construct only the build variables; do not export the host environment."""
    roots, directories, tools = (toolchain[name] for name in ("roots", "directories", "tools"))
    system_root = PureWindowsPath(os.environ.get("SystemRoot", ""))
    if not system_root.is_absolute() or not re.fullmatch(r"[A-Za-z]:", system_root.drive):
        raise AgentToolError("Windows builds require an absolute drive-based SystemRoot.")
    required = ("SystemRoot", "WINDIR", "COMSPEC")
    environment = {key: os.environ[key] for key in required if key in os.environ}
    temporary = cache / "temp"
    temporary.mkdir(parents=True, exist_ok=True)
    profile = cache / "build-profile"
    program_data, public = cache / "build-program-data", cache / "build-public"
    for directory in (profile, profile / "AppData/Local", profile / "AppData/Roaming", program_data, public):
        directory.mkdir(parents=True, exist_ok=True)
    environment.update({
        "TEMP": str(temporary), "TMP": str(temporary),
        # Some Windows Known Folder APIs still resolve token/OS paths. These
        # variables own environment-based outputs; they do not isolate the token.
        "SystemDrive": system_root.drive, "ProgramData": str(program_data),
        "ALLUSERSPROFILE": str(program_data), "PUBLIC": str(public),
        "USERPROFILE": str(profile), "HOMEDRIVE": profile.drive,
        "HOMEPATH": str(profile)[len(profile.drive):],
        "LOCALAPPDATA": str(profile / "AppData/Local"), "APPDATA": str(profile / "AppData/Roaming"),
        "PATH": os.pathsep.join(map(str, (tools["cl"].parent, tools["msbuild"].parent,
                                           directories["sdk_bin"], tools["python"].parent,
                                           Path(os.environ["SystemRoot"]) / "System32"))),
        "INCLUDE": os.pathsep.join(map(str, (directories["vc_tools"] / "include",
               directories["sdk_include"] / "ucrt", directories["sdk_include"] / "shared",
               directories["sdk_include"] / "um"))),
        "LIB": os.pathsep.join(map(str, (directories["vc_tools"] / "lib/x64",
               directories["sdk_lib"] / "ucrt/x64", directories["sdk_lib"] / "um/x64"))),
        "VSINSTALLDIR": str(roots["vs"]) + os.sep,
        "VCToolsInstallDir": str(directories["vc_tools"]) + os.sep,
        "VCToolsVersion": toolchain["lock"]["msvc_toolset_version"],
        "VCTargetsPath": str(directories["vc_targets"]) + os.sep,
        "WindowsSdkDir": str(roots["sdk"]) + os.sep,
        "UniversalCRTSdkDir": str(roots["sdk"]) + os.sep,
        "WindowsSDKVersion": "10.0.28000.0\\", "UCRTVersion": "10.0.28000.0",
        "DISTUTILS_USE_SDK": "1", "MSSdk": "1", "PIP_NO_INDEX": "1",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PIP_CONFIG_FILE": os.devnull,
        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "STATIC": "true", "STATIC_DEPS": "false",
        "WITH_CYTHON": "true",
    })
    return environment


def native_steps(cache: Path, toolchain: dict) -> list[dict]:
    """Use producer projects/Makefiles, with explicit isolated build properties."""
    source = cache / "sources"
    tools, dirs = toolchain["tools"], toolchain["directories"]
    iconv = cache / "native/iconv"
    zlib, xml, xslt = (source / name for name in ("zlib", "libxml2", "libxslt"))
    include = ";".join(map(str, (zlib, source / "libiconv/source/include")))
    libraries = ";".join(map(str, (zlib, iconv / "lib")))
    msbuild = [str(tools["msbuild"]), "libiconv_static/libiconv_static.vcxproj", "/nologo", "/m:2",
               "/p:Configuration=Release", "/p:Platform=x64", "/p:PlatformToolset=v143",
               "/p:WindowsTargetPlatformVersion=10.0.28000.0",
               "/p:VCToolsVersion=" + toolchain["lock"]["msvc_toolset_version"],
               "/p:VCToolsInstallDir=" + str(dirs["vc_tools"]) + os.sep,
               "/p:WindowsSdkDir=" + str(toolchain["roots"]["sdk"]) + os.sep,
               "/p:UniversalCRTSdkDir=" + str(toolchain["roots"]["sdk"]) + os.sep,
               "/p:UCRTContentRoot=" + str(toolchain["roots"]["sdk"]) + os.sep,
               "/p:TargetUniversalCRTVersion=10.0.28000.0",
               "/p:UCRTVersion=10.0.28000.0",
               "/p:OutDir=" + str(iconv) + os.sep,
               "/p:IntDir=" + str(iconv / "obj") + os.sep,
               "/p:UserRootDir=" + str(cache / "empty-user-props") + os.sep,
               "/p:ImportDirectoryBuildProps=false", "/p:ImportDirectoryBuildTargets=false",
               # This C-only producer target requires no host NETFX developer SDK.
               # Clear both UAP path properties and the later legacy SDK fallbacks.
               "/p:DotNetSdk_IncludePath=", "/p:DotNetSdk_LibraryPath_x64=",
               "/p:NETFXKitsDir=", "/p:NETFXSDKDir="]
    cscript = str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/cscript.exe")
    return [
        {"name": "libiconv", "cwd": source / "libiconv/MSVC17", "argv": msbuild},
        {"name": "zlib", "cwd": zlib, "argv": [str(tools["nmake"]), "/nologo", "-f", "win32/Makefile.msc", "zlib_a.lib"]},
        {"name": "zlib-name", "copy": (zlib / "zlib_a.lib", zlib / "zlib.lib")},
        {"name": "iconv-name", "copy": (iconv / "lib/libiconv_a.lib", iconv / "lib/iconv_a.lib")},
        {"name": "configure-libxml2", "cwd": xml / "win32", "argv": [cscript, "//nologo", "configure.js", "lib=" + libraries, "include=" + include, "vcmanifest=yes", "zlib=yes", "cruntime=/MD"]},
        {"name": "libxml2", "cwd": xml / "win32", "argv": [str(tools["nmake"]), "/nologo", "libxmla"]},
        {"name": "configure-libxslt", "cwd": xslt / "win32", "argv": [cscript, "//nologo", "configure.js", "lib=" + libraries + ";" + str(xml / "win32/bin.msvc"), "include=" + include + ";" + str(xml / "include"), "vcmanifest=yes", "zlib=yes", "cruntime=/MD"]},
        {"name": "libxslt", "cwd": xslt / "win32", "argv": [str(tools["nmake"]), "/nologo", "libxslta", "libexslta",
            "EXTRA_CFLAGS=/DLIBXML_STATIC"]},
    ]


def save_json(path: Path, data: dict) -> None:
    if path.exists():
        raise AgentToolError(f"Preserve the existing receipt: {path.name}")
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def normalize_libiconv_projects(source: Path) -> list[dict]:
    """Derive the three LF project views needed by the exact producer patch."""
    views = []
    for name in ("MSVC16/libiconv_static/libiconv_static.vcxproj",
                 "MSVC17/libiconv_dll/libiconv_dll.vcxproj",
                 "MSVC17/libiconv_static/libiconv_static.vcxproj"):
        path = source / name
        raw = path.read_bytes()
        normalized = raw.replace(b"\r\n", b"\n")
        if b"\r" in normalized:
            raise AgentToolError("Unexpected lone CR in the producer's project source.")
        before = artifact(path)
        path.write_bytes(normalized)
        views.append({"path": name, "operation": "CRLF to LF only in owned build-source view",
                      "raw_source": before, "build_view": artifact(path)})
    return views


def security_patch_inputs(root: Path | None = None) -> list[tuple[dict, Path]]:
    """Bind reviewed patch bytes before creating or altering a source cache."""
    directory = ROOT if root is None else root
    result = []
    for record in SECURITY_PATCHES:
        path = directory / relative_path(record["path"])
        verify_file(path, record)
        result.append((record, path))
    return result


def verify_security_sources(source: Path, *, after: bool) -> None:
    field = "after_sha256" if after else "before_sha256"
    for component, files in SECURITY_SOURCE_FILES.items():
        for relative, record in files.items():
            path = source / component / relative_path(relative)
            if sha256(path) != record[field]:
                raise AgentToolError(f"Security source {'postimage' if after else 'preimage'} differs: {relative}")


def prepare_asset_files(cache: Path) -> dict:
    source = cache / "sources/libxslt/libxslt/xsltInternals.h"
    name = "includes/libxslt/xsltInternals.h"
    observed = artifact(source)
    if observed != ASSET_FILES[name]:
        raise AgentToolError("The header must match the corrected libxslt source used for the build.")
    target = cache / "assets" / relative_path(name)
    target.parent.mkdir(parents=True)
    with source.open("rb") as stream, target.open("xb") as result:
        shutil.copyfileobj(stream, result)
    verify_file(target, observed)
    return {name: observed}


def prepare_sources(cache: Path, source_roots: list[Path], fixture: bool = False) -> dict:
    if cache.exists():
        raise AgentToolError("Preparation requires a fresh owned build cache.")
    selected = {}
    for source in SOURCES:
        matches = [root / source.filename for root in source_roots if (root / source.filename).is_file()]
        if not matches:
            raise AgentToolError(f"Missing fixed source archive: {source.filename}")
        verify_file(matches[0], {"bytes": source.bytes, "sha256": source.sha256})
        selected[source.name] = matches[0]
    patch = ROOT / FIXTURE_PATCH
    if fixture and sha256(patch) != FIXTURE_PATCH_SHA256:
        raise AgentToolError("The benign GNU libiconv fixture patch differs.")
    security = security_patch_inputs()
    git = shutil.which("git")
    if not git:
        raise AgentToolError("Git is required for the declared producer/fixture patches.")
    cache.mkdir(parents=True)
    for source in SOURCES:
        extract_source(selected[source.name], cache / "sources" / source.name)
    verify_security_sources(cache / "sources", after=False)
    producer_patch = cache / "sources/producer/libiconv.patch"
    if sha256(producer_patch) != PRODUCER_PATCH_SHA256:
        raise AgentToolError("Producer libiconv project patch differs.")
    source_views = normalize_libiconv_projects(cache / "sources/libiconv")
    temporary = cache / "temp"
    temporary.mkdir()
    environment = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC") if key in os.environ}
    environment.update({"PATH": str(Path(git).parent), "TEMP": str(temporary), "TMP": str(temporary),
                        "GIT_CEILING_DIRECTORIES": str(cache)})
    applications = []
    patch_steps = [(record["name"], path, record["component"]) for record, path in security]
    patch_steps += [("producer", producer_patch, "libiconv")]
    if fixture:
        patch_steps.append(("fixture", patch, "libiconv"))
    for name, path, component in patch_steps:
        for check in (True, False):
            command = [git, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "apply"]
            if check:
                command.append("--check")
            command.append(str(path))
            log = make_log_path(ROOT, label="lxml_native_patch_" + name + ("_check" if check else "_apply"))
            result = run_monitored(command, cwd=cache / "sources" / component, log_path=log,
                                   review_after=60, hard_timeout=60, env=environment)
            if result.returncode:
                raise AgentToolError("Declared source patch failed; preserve the source cache and log.")
            applications.append({"patch": name, "component": component, "check": check, "patch_sha256": sha256(path),
                                 "exit_code": result.returncode, "log_sha256": sha256(log)})
    verify_security_sources(cache / "sources", after=True)
    asset_files = prepare_asset_files(cache)
    (cache / "empty-user-props").mkdir()
    state = {
        "schema": "pyxcybsim.lxml-native-preparation.v2",
        "frontend": FRONTEND,
        "qualification_fixture": fixture,
        "recipe": artifact(Path(__file__)),
        "source_archives": {source.name: {"revision": source.revision,
            "filename": source.filename, "bytes": source.bytes, "sha256": source.sha256} for source in SOURCES},
        "baseline_libxml2_revision": BASE_LIBXML2_REVISION,
        "corrective_commits": list(CORRECTIVE_COMMITS),
        "security_patches": list(SECURITY_PATCHES),
        "security_source_files": SECURITY_SOURCE_FILES,
        "security_state": "SOURCE_SELECTED_BINARY_PENDING",
        "asset_files": asset_files,
        "libxml2_source_selection": "minimal descendant containing the seven fixes and twelve preceding maintenance/security commits",
        "patch_applications": applications,
        "source_views": source_views,
        "patch_tool": artifact(Path(git)),
        "source_inventory": tree_inventory(cache / "sources"),
        "native_build_completed": False,
        "runtime_qualified": False,
    }
    save_json(cache / "PREPARATION.json", state)
    save_json(cache / "BUILD-RECIPE.json", build_recipe(state))
    return state


def build_recipe(preparation: dict) -> dict:
    """A declarative recipe is not an executable or a completed build receipt."""
    if preparation.get("asset_files") != ASSET_FILES:
        raise AgentToolError("Preparation must identify the exact corrected header asset.")
    planned = {
        "roots": {name: Path("<" + name.upper() + ">") for name in ("vs", "sdk", "python")},
        "directories": {name: Path("<" + name.upper() + ">") for name in
            ("vc_tools", "vc_targets", "sdk_include", "sdk_lib", "sdk_bin", "python_include", "python_lib")},
        "tools": {role: Path("<" + role.upper() + ">") for role in
            ("msbuild", "cl", "lib", "link", "nmake", "python")},
        "lock": {"msvc_toolset_version": "<VERIFIED-14.44-SELECTOR>"},
    }
    steps = []
    for step in native_steps(Path("<CACHE>"), planned):
        steps.append({key: [str(item) for item in value] if isinstance(value, (list, tuple))
                      else str(value) for key, value in step.items()})
    return {
        "schema": "pyxcybsim.lxml-native-build-recipe.v2",
        "state": "PREPARED_NATIVE_EXECUTION_BLOCKED",
        "native_tools_executed": False,
        "qualification_fixture": preparation["qualification_fixture"],
        "frontend": FRONTEND,
        "source_archives": preparation["source_archives"],
        "security_patches": list(SECURITY_PATCHES),
        "security_source_files": SECURITY_SOURCE_FILES,
        "asset_files": preparation["asset_files"],
        "native_steps": steps,
        "python_build_versions": {"Cython": "3.2.9", "setuptools": "84.2.1", "wheel": "0.48.0",
            "build": "1.5.0", "packaging": "26.3", "pyproject_hooks": "1.2.0", "colorama": "0.4.6"},
        "frontend_environment": {"STATIC": "true", "STATIC_DEPS": "false", "STATICBUILD": "UNSET",
            "WITH_CYTHON": "true", "LXML_STATIC_INCLUDE_DIRS": "<LIBXML2-INCLUDE>;<LIBXSLT-INCLUDE>;<ZLIB-INCLUDE>;<ICONV-INCLUDE>",
            "LXML_STATIC_LIBRARY_DIRS": "<OWNED-STATIC-LIBRARIES>",
            "LXML_STATIC_CFLAGS": "/DLIBXML_STATIC /DLIBXSLT_STATIC /DLIBEXSLT_STATIC"},
        "frontend_command": ["<ISOLATED-BUILD-PYTHON>", "-m", "build", "--wheel", "--no-isolation", "--outdir", "<INTERMEDIATE-WHEEL-DIR>"],
        "required_static_libraries": ["libxslt_a.lib", "libexslt_a.lib", "libxml2_a.lib", "iconv_a.lib", "zlib.lib"],
        "native_runtime_contract": "/MD; no separate iconv/XML DLL; preserve both lxml extension APIs",
        "execution_prerequisites": [
            "Exact raw Microsoft catalog or independently verified publisher attestation covering the exact payload hashes",
            "Verified selected payload bytes, isolated complete MSVC 14.44 environment and genuine MSBuild/VC targets",
            "SDK 10.0.28000.0 from the approved 28000.2270 packages; CPython 3.12.16 x64 headers/import library",
            "Pinned offline build wheels, approved relocatable input lock and qualified source-to-input adapter",
        ],
        "output_contract": {"schema": "pyxcybsim.lxml-native-build.v1", "default_directory": "dist/r4lxml",
            "artifacts": list(ARTIFACT_NAMES), "license_files": "complete source-derived notices",
            "asset_files": ASSET_FILES,
            "provenance": "BUILD-PROVENANCE.json; actual input/library/tool/command and source identities",
            "runtime_lock_schema": "pyxcybsim.lxml-native-runtime.v1",
            "upstream_helpers": "Retain the five original helper extensions; qualify CAPI names/signatures and ordinary behavior"},
        "qualification_required": ["PE/import comparison", "both extension imports and helper/CAPI checks",
            "ordinary Unicode/windows-1252/XMLSchema/XSLT/gzip serialization", "both FMI engines and import orders",
            "Exact corrected header asset; no ABI claim for external C clients accessing changed RVT structures",
            "separate benign GNU libiconv marker fixture; never a release candidate"],
        "limits": "No native build, wheel, relink, ABI compatibility or runtime qualification has completed in this preparation stage.",
    }


def require_native_execution_inputs(lock_path: Path | None, expected_sha256: str | None) -> dict:
    if lock_path is None or expected_sha256 is None:
        raise AgentToolError("BLOCKED_NATIVE_INPUTS: an exact vendor-verified MSVC 14.44 input lock is required; native tools were not executed.")
    if not re.fullmatch(r"[a-f0-9]{64}", expected_sha256) or sha256(lock_path) != expected_sha256:
        raise AgentToolError("BLOCKED_NATIVE_INPUTS: toolchain lock SHA256 differs; native tools were not executed.")
    from tools.agent.provision_msvc_layout import load_toolchain
    try:
        return load_toolchain(lock_path, expected_sha256)
    except AgentToolError as error:
        raise AgentToolError("BLOCKED_NATIVE_ADAPTER: " + str(error)) from error


def owned_path(path: Path, *, exists: bool) -> Path:
    """Keep all build writes in dist, without traversing filesystem links."""
    absolute = Path(os.path.abspath(path))
    if not absolute.is_relative_to((ROOT / "dist").resolve()):
        raise AgentToolError("Build paths must stay within the worktree dist directory.")
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise AgentToolError("Build paths must not traverse a reparse point.")
    if absolute.exists() != exists:
        raise AgentToolError("Use an existing preparation and fresh output directory.")
    return absolute


def load_preparation(cache: Path, expected_sha256: str, fixture: bool) -> dict:
    """Require the reviewed immutable preparation and its full source inventory."""
    manifest = cache / "PREPARATION.json"
    if not re.fullmatch(r"[a-f0-9]{64}", expected_sha256 or "") or sha256(manifest) != expected_sha256:
        raise AgentToolError("The reviewed PREPARATION.json SHA256 differs.")
    preparation = json.loads(manifest.read_bytes())
    archives = {source.name: {"revision": source.revision, "filename": source.filename,
                "bytes": source.bytes, "sha256": source.sha256} for source in SOURCES}
    if (preparation.get("schema") != "pyxcybsim.lxml-native-preparation.v2"
            or preparation.get("frontend") != FRONTEND
            or preparation.get("source_archives") != archives
            or preparation.get("qualification_fixture") is not fixture
            or preparation.get("security_patches") != list(SECURITY_PATCHES)
            or preparation.get("security_source_files") != SECURITY_SOURCE_FILES
            or preparation.get("asset_files") != ASSET_FILES
            or preparation.get("source_inventory") != tree_inventory(cache / "sources")):
        raise AgentToolError("Preparation contract or source bytes differ from the reviewed unit.")
    security_patch_inputs()
    verify_security_sources(cache / "sources", after=True)
    for name, expected in ASSET_FILES.items():
        verify_file(cache / "assets" / relative_path(name), expected)
    return preparation


def checked_build_wheels(directory: Path) -> list[Path]:
    """Use exactly the seven reviewed wheels; never ask a resolver for packages."""
    directory = Path(os.path.abspath(directory if directory.is_absolute() else ROOT / directory))
    selected = []
    for name, expected in BUILD_WHEELS.items():
        path = directory / name
        verify_file(path, expected)
        selected.append(path)
    return selected


def clone_build_python(source: Path, destination: Path) -> dict:
    """Copy the qualified base as ordinary files before any Python execution."""
    destination = owned_path(destination, exists=False)
    before = tree_inventory(source)
    directories = sorted(path.relative_to(source).as_posix() for path in source.rglob("*") if path.is_dir())
    shutil.copytree(source, destination, copy_function=shutil.copyfile)
    copied = tree_inventory(destination)
    if copied != before or tree_inventory(source) != before:
        raise AgentToolError("The complete build Python clone differs from its qualified source.")
    for name in before:
        original, clone = source / relative_path(name), destination / relative_path(name)
        if os.path.samefile(original, clone) or clone.stat().st_nlink != 1:
            raise AgentToolError("Build Python requires independent ordinary files, never hardlinks.")
    return {"source_root": str(source), "clone_root": str(destination),
            "copy_method": "shutil.copyfile; ordinary independent files",
            "source_inventory": before, "clone_inventory_before": copied,
            "directory_paths_before": directories}


def validate_build_python_clone(clone: Path, baseline: dict) -> dict:
    """Only cache bytecode may be added/regenerated in the disposable clone."""
    before = baseline["clone_inventory_before"]
    after = tree_inventory(clone)
    removed = set(before) - set(after)
    changed = {name for name in after if before.get(name) != after[name]}
    if removed or any(Path(name).parent.name != "__pycache__" or not name.endswith(".pyc") for name in changed):
        raise AgentToolError("Build Python clone changed outside permitted __pycache__/*.pyc files.")
    directories = sorted(path.relative_to(clone).as_posix() for path in clone.rglob("*") if path.is_dir())
    prior_dirs = set(baseline["directory_paths_before"])
    if prior_dirs - set(directories) or any(Path(name).name != "__pycache__" for name in set(directories) - prior_dirs):
        raise AgentToolError("Build Python clone changed outside permitted cache directories.")
    return {**baseline, "clone_inventory_after": after, "directory_paths_after": directories,
            "permitted_bytecode_changes": sorted(changed), "non_bytecode_files_unchanged": True}


def cloned_python_toolchain(toolchain: dict, clone: Path) -> dict:
    """Redirect Python roots/paths only; native compiler/SDK identities stay fixed."""
    original = toolchain["roots"]["python"]
    redirected = {**toolchain, "roots": dict(toolchain["roots"]),
                  "directories": dict(toolchain["directories"]), "tools": dict(toolchain["tools"])}
    redirected["roots"]["python"] = clone
    redirected["tools"]["python"] = clone / toolchain["tools"]["python"].relative_to(original)
    for name in ("python_include", "python_lib"):
        redirected["directories"][name] = clone / toolchain["directories"][name].relative_to(original)
    return redirected


def revalidate_complete_toolchain(toolchain: dict, lock_path: Path, lock_sha256: str) -> None:
    """Repeat the shared full-tree admission, rather than checking a file subset."""
    current = require_native_execution_inputs(lock_path, lock_sha256)
    if any(current[name] != toolchain[name] for name in ("roots", "directories", "tools", "lock")):
        raise AgentToolError("The qualified toolchain identity changed during the build.")


def frontend_environment(toolchain: dict, cache: Path, python: Path) -> dict[str, str]:
    environment = build_environment(toolchain, cache)
    source = cache / "sources"
    includes = [source / "libxml2/include", source / "libxslt", source / "zlib",
                source / "libiconv/source/include"]
    libraries = [source / "libxml2/win32/bin.msvc", source / "libxslt/win32/bin.msvc",
                 source / "zlib", cache / "native/iconv/lib"]
    environment.update({
        "PATH": str(python.parent) + os.pathsep + environment["PATH"],
        "LXML_STATIC_INCLUDE_DIRS": os.pathsep.join(map(str, includes)),
        "LXML_STATIC_LIBRARY_DIRS": os.pathsep.join(map(str, libraries)),
        "LXML_STATIC_CFLAGS": "/DLIBXML_STATIC /DLIBXSLT_STATIC /DLIBEXSLT_STATIC",
        "PIP_NO_BUILD_ISOLATION": "1",
    })
    return environment


def static_libraries(cache: Path) -> dict[str, Path]:
    source = cache / "sources"
    return {
        "libxml2_a.lib": source / "libxml2/win32/bin.msvc/libxml2_a.lib",
        "libxslt_a.lib": source / "libxslt/win32/bin.msvc/libxslt_a.lib",
        "libexslt_a.lib": source / "libxslt/win32/bin.msvc/libexslt_a.lib",
        "iconv_a.lib": cache / "native/iconv/lib/iconv_a.lib",
        "zlib.lib": source / "zlib/zlib.lib",
    }


def export_build(cache: Path, output: Path, wheel: Path, preparation: dict,
                 inputs: dict, commands: list[dict], libraries: dict[str, dict]) -> dict:
    """Export a discrete pair and source-derived notices, without changing pins."""
    output = owned_path(output, exists=False)
    extensions = wheel_extensions(wheel)
    verify_security_sources(cache / "sources", after=True)
    output.mkdir(parents=True)
    artifacts = {}
    for name, data in extensions.items():
        path = output / name
        with path.open("xb") as stream:
            stream.write(data)
        artifacts[name] = artifact(path)
    for name, expected in ASSET_FILES.items():
        source = cache / "assets" / relative_path(name)
        verify_file(source, expected)
        target = output / relative_path(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    notices = {}
    for component in ("lxml", "libxml2", "libxslt", "libiconv", "zlib"):
        root = cache / "sources" / component
        for path in sorted(root.rglob("*")):
            if path.is_file() and re.match(r"(?i)^(copying|license|copyright|notice)([._-]|$)", path.name):
                name = "licenses/" + component + "/" + path.relative_to(root).as_posix()
                target = output / relative_path(name)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                notices[name] = artifact(target)
    if not notices or not any("libiconv" in name and name.endswith("COPYING.LIB") for name in notices):
        raise AgentToolError("The source-derived GNU libiconv license must accompany the pair.")
    record = {
        "schema": "pyxcybsim.lxml-native-build.v1", "frontend": FRONTEND,
        "qualification_fixture": preparation["qualification_fixture"],
        "components": {source.name: {"source_revision": source.revision,
            "source_archive": {"filename": source.filename, "bytes": source.bytes, "sha256": source.sha256}}
            for source in SOURCES if source.name not in ("lxml", "producer")},
        "source_patches": list(SECURITY_PATCHES), "producer_patch_sha256": PRODUCER_PATCH_SHA256,
        "fixture_patch_sha256": FIXTURE_PATCH_SHA256 if preparation["qualification_fixture"] else None,
        "asset_files": ASSET_FILES, "artifacts": artifacts, "license_files": notices,
        "preparation": artifact(cache / "PREPARATION.json"), "build_recipe": artifact(Path(__file__)),
        "source_inventory_before": preparation["source_inventory"],
        "source_inventory_after": tree_inventory(cache / "sources"),
        "inputs": inputs, "commands": commands, "static_libraries": libraries,
        "intermediate_wheel": {"file": wheel.name, **artifact(wheel)},
        "runtime_contract": "/MD; static XML/XSLT/GNU libiconv/zlib; only etree/objectify overlay",
        "upstream_helpers": "Original five helper extensions retained by the portable overlay consumer",
        "native_build_completed": True, "runtime_qualified": False,
        "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    manifest = output / "BUILD-PROVENANCE.json"
    save_json(manifest, record)
    if preparation["qualification_fixture"] is False:
        save_json(output / "RUNTIME-LOCK.json", runtime_lock(record, sha256(manifest)))
    return record


def run_build(cache: Path, output: Path, preparation_sha256: str, fixture: bool,
              lock_path: Path, lock_sha256: str, wheel_directory: Path) -> dict:
    """Run only after shared admission, with durable evidence for every command."""
    toolchain = require_native_execution_inputs(lock_path, lock_sha256)
    cache = owned_path(cache, exists=True)
    output = owned_path(output, exists=False)
    preparation = load_preparation(cache, preparation_sha256, fixture)
    wheels = checked_build_wheels(wheel_directory)
    if any((cache / name).exists() for name in ("BUILD-STARTED.json", "build-python", "build-python-base")):
        raise AgentToolError("Use a fresh source preparation; preserve the earlier build attempt.")
    tools = toolchain["tools"]
    inputs = {"toolchain_lock": artifact(lock_path), "tools": {role: artifact(path) for role, path in tools.items()},
              "build_wheels": {path.name: artifact(path) for path in wheels},
              "python_include": tree_inventory(toolchain["directories"]["python_include"]),
              "python_lib": tree_inventory(toolchain["directories"]["python_lib"])}
    commands = []
    python_base = cache / "build-python-base"
    inputs["python_base_clone"] = clone_build_python(toolchain["roots"]["python"], python_base)
    build_toolchain = cloned_python_toolchain(toolchain, python_base)
    environment = build_environment(build_toolchain, cache)
    save_json(cache / "BUILD-STARTED.json", {"preparation": artifact(cache / "PREPARATION.json"),
        "recipe": artifact(Path(__file__)), "inputs": inputs, "qualification_fixture": fixture})

    def step(name: str, argv: list, cwd: Path, env: dict, timeout: int = 1800) -> None:
        log = make_log_path(ROOT, label="lxml_native_" + name)
        command = [str(value) for value in argv]
        result = run_monitored(command, cwd=cwd, env=env, log_path=log, review_after=60, hard_timeout=timeout)
        commands.append({"name": name, "argv": command, "cwd": str(cwd), "exit_code": result.returncode,
                         "log": log.relative_to(ROOT).as_posix(), "log_sha256": sha256(log)})
        (cache / "BUILD-COMMANDS.json").write_text(json.dumps(commands, indent=2) + "\n", encoding="utf-8")
        if result.returncode:
            raise AgentToolError(f"Native build step {name} failed; preserve its cache/log ({result.returncode}).")

    python = cache / "build-python/Scripts/python.exe"
    step("python_venv", [build_toolchain["tools"]["python"], "-I", "-B", "-m", "venv", "--without-pip", cache / "build-python"], cache, environment, 120)
    step("python_ensurepip", [python, "-I", "-B", "-m", "ensurepip", "--default-pip"], cache, environment, 120)
    step("python_wheels", [python, "-I", "-B", "-m", "pip", "install", "--no-index", "--no-deps",
        "--disable-pip-version-check", *wheels], cache, environment, 120)
    probe = cache / "BUILD-PYTHON-IDENTITY.py"
    with probe.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(BUILD_PYTHON_PROBE)
    step("python_identity", [python, "-I", "-B", probe, python_base], cache, environment, 120)
    inputs["build_python_identity_probe"] = artifact(probe)
    for action in native_steps(cache, toolchain):
        if "copy" in action:
            source, target = action["copy"]
            if target.exists():
                raise AgentToolError("A static library target already exists in this fresh build.")
            shutil.copyfile(source, target)
        else:
            step(action["name"], action["argv"], action["cwd"], environment)
    libraries = {name: artifact(path) for name, path in static_libraries(cache).items()}
    wheel_output = cache / "intermediate-wheels"
    step("frontend_wheel", [python, "-I", "-B", "-m", "build", "--wheel", "--no-isolation", "--outdir", wheel_output],
         cache / "sources/lxml", frontend_environment(build_toolchain, cache, python), 3600)
    matches = list(wheel_output.glob("lxml-6.1.3-cp312-cp312-win_amd64.whl"))
    if (len(matches) != 1 or inputs["build_wheels"] != {path.name: artifact(path) for path in wheels}
            or inputs["tools"] != {role: artifact(path) for role, path in tools.items()}
            or inputs["toolchain_lock"] != artifact(lock_path)
            or inputs["python_include"] != tree_inventory(toolchain["directories"]["python_include"])
            or inputs["python_lib"] != tree_inventory(toolchain["directories"]["python_lib"])):
        raise AgentToolError("The expected intermediate wheel or original build inputs changed.")
    inputs["python_base_clone"] = validate_build_python_clone(python_base, inputs["python_base_clone"])
    revalidate_complete_toolchain(toolchain, lock_path, lock_sha256)
    return export_build(cache, output, matches[0], preparation, inputs, commands, libraries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("prepare", "build"), required=True)
    parser.add_argument("--cache", type=Path, default=ROOT / "dist/l7-r4-lxml-build-cache-v2")
    parser.add_argument("--source-dir", type=Path, action="append", default=[])
    parser.add_argument("--fixture", action="store_true", help="Prepare a separate benign GNU libiconv replacement source tree.")
    parser.add_argument("--toolchain-lock", type=Path)
    parser.add_argument("--toolchain-lock-sha256")
    parser.add_argument("--preparation-sha256", help="Reviewed exact PREPARATION.json identity required for build.")
    parser.add_argument("--build-wheel-dir", type=Path, help="Existing directory containing the seven pinned build wheels.")
    parser.add_argument("--out", type=Path, default=ROOT / "dist/r4lxml")
    args = parser.parse_args(argv)
    build_started = False
    try:
        if args.phase == "build":
            require_native_execution_inputs(args.toolchain_lock, args.toolchain_lock_sha256)
            if not args.preparation_sha256 or args.build_wheel_dir is None:
                raise AgentToolError("Build requires the reviewed preparation hash and pinned wheel directory.")
            cache = owned_path(args.cache, exists=True)
            if (cache / "BUILD-STARTED.json").exists():
                raise AgentToolError("Preserve the earlier build attempt and use a fresh source preparation.")
            build_started = True
            record = run_build(cache, args.out, args.preparation_sha256, args.fixture,
                               args.toolchain_lock, args.toolchain_lock_sha256, args.build_wheel_dir)
            print(json.dumps({"state": "BUILT_NOT_RUNTIME_QUALIFIED", "output": str(args.out),
                "native_tools_executed": True, "qualification_fixture": args.fixture,
                "artifacts": record["artifacts"], "runtime_lock_written": not args.fixture}, indent=2))
            return 0
        cache = args.cache.resolve()
        if not cache.is_relative_to((ROOT / "dist").resolve()):
            raise AgentToolError("Build caches must stay within the worktree's ignored dist directory.")
        sources = args.source_dir or [ROOT / "dist/l7-r4-lxml-build-inputs/sources", ROOT / "dist/l7-r4-lxml-correspondence/sources"]
        state = prepare_sources(cache, [source.resolve() for source in sources], args.fixture)
        print(json.dumps({"state": "PREPARED", "cache": str(cache),
            "source_files": len(state["source_inventory"]), "native_tools_executed": False,
            "qualification_fixture": args.fixture, "recipe_sha256": sha256(cache / "BUILD-RECIPE.json")}, indent=2))
        return 0
    except (AgentToolError, OSError, ValueError) as exc:
        attempted = build_started and (args.cache / "BUILD-STARTED.json").exists()
        print(json.dumps({"state": "FAILED" if attempted else "BLOCKED", "reason": str(exc),
                          "native_execution_attempted": bool(attempted),
                          "native_tools_executed": None if attempted else False,
                          "execution_evidence": str(args.cache / "BUILD-COMMANDS.json") if attempted else None}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

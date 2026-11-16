"""Plan or provision an isolated MSVC layout without executing acquired tools.

Admission requires an exact manifest promoted by a reviewed source-level pin.
Every consumed package/part is bound to that independently qualified set.
Catalog claims, receipts and VERIFIED strings cannot enable admission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
from typing import BinaryIO
from urllib.parse import unquote_to_bytes
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.agent._common import AgentToolError

TOOLSET = "14.44.35207"  # Actual installed selector, not package servicing version.
SDK_VERSION = "10.0.28000.0"
SCHEMA = "pyxcybsim.msvc-layout-plan.v1"
MAX_PACKAGE_BYTES = 256 * 1024**2
MAX_PART_BYTES = 512 * 1024**2
MAX_EXPANDED_BYTES = 4 * 1024**3
MAX_PARTS = 100000
ALLOWED_ROOTS = frozenset(("VC", "MSBuild", "Common7", "DIA SDK"))
# The producer's VC target packages use Contents/Msbuild while the engine uses
# Contents/MSBuild. This reviewed root-only mapping represents their shared
# Windows directory. Original member/part URI bytes remain in provenance.
ROOT_SPELLINGS = {"Msbuild": "MSBuild"}
MANIFEST_RELATIVE = "packaging/msvc_build_inputs.json"
# Only a reviewed source change may promote the exact independently qualified
# manifest. Do not accept a caller-provided manifest hash or a JSON status.
REGISTERED_MANIFEST_SHA256: str | None = "03d9940b9a9093477a29200c15841bfd0b210e0b5652d4204003912341715b42"
MANIFEST_SCHEMA = "pyxcybsim.msvc-build-inputs.v1"
LOCK_SCHEMA = "pyxcybsim.msvc-toolchain-lock.v1"
PYTHON_ARCHIVE = {
    "file": "cpython-3.12.16+20261110-x86_64-pc-windows-msvc-install_only_stripped.tar.gz",
    "bytes": 22365213,
    "sha256": "355ee61b8207b91574491b1c6dc9b0ebb4408fc56bfafe498f3ef439314b52dc",
}

# Exact directory names observed in the retained layout. They identify inputs,
# not authenticated producer pins. All Contents files are kept, including
# sibling DLLs/tasks, both target architectures and Store-container import libs.
OBSERVED_PACKAGES = (
    "Microsoft.VC.14.44.17.14.CRT.Headers.base,version=14.44.35220",
    "Microsoft.VC.14.44.17.14.CRT.x64.Desktop.base,version=14.44.35226",
    "Microsoft.VC.14.44.17.14.CRT.x86.Desktop.base,version=14.44.35226",
    "Microsoft.VC.14.44.17.14.CRT.x64.Store.base,version=14.44.35226",
    "Microsoft.VC.14.44.17.14.CRT.x86.Store.base,version=14.44.35226",
    "Microsoft.VC.14.44.17.14.Props,version=14.44.35230",
    "Microsoft.VC.14.44.17.14.Props.x64,version=14.44.35230",
    "Microsoft.VC.14.44.17.14.Props.x86,version=14.44.35230",
    "Microsoft.VC.14.44.17.14.Tools.Core.Props,version=14.44.35208",
    "Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX64.base,version=14.44.35230,chip=x64",
    "Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX86.base,version=14.44.35230,chip=x64",
    "Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX64.Res.base,version=14.44.35230,chip=x64,language=en-US",
    "Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX86.Res.base,version=14.44.35230,chip=x64,language=en-US",
    "Microsoft.VisualCpp.DIA.SDK,version=14.44.35215",
    "Microsoft.VisualCpp.Tools.Core.x86,version=14.44.35208",
    "Microsoft.VisualCpp.Servicing.Redist,version=14.44.35211",
    "Microsoft.VisualStudio.VC.DevCmd,version=17.14.36130.4,productarch=neutral",
    "Microsoft.VisualStudio.VC.vcvars,version=17.14.36518.7,productarch=neutral",
    "Microsoft.VisualStudio.VsDevCmd.Core.DotNet,version=17.14.36015.10,productarch=neutral",
    "Microsoft.VisualStudio.VsDevCmd.Core.WinSdk,version=17.14.36015.10,productarch=neutral",
    "Microsoft.VisualStudio.VsDevCmd.Ext.NetFxSdk,version=17.14.36130.4,productarch=neutral",
    "Microsoft.Build,version=17.14.60.2643110,chip=neutral,language=neutral",
    "Microsoft.Build.Dependencies,version=17.14.36015.10,productarch=neutral",
    "Microsoft.VisualStudio.VC.MSBuild.v170.Base,version=17.14.36518.7,productarch=neutral",
    "Microsoft.VisualStudio.VC.MSBuild.v170.Base.Resources,version=17.14.37502.0,language=en-US,productarch=neutral",
    "Microsoft.VisualStudio.VC.MSBuild.v170.X64,version=17.14.36015.10,productarch=neutral",
    "Microsoft.VisualStudio.VC.MSBuild.v170.X64.v143,version=17.14.36015.10,productarch=neutral",
    "Microsoft.VisualStudio.VC.MSBuild.v170.X86,version=17.14.36015.10,productarch=neutral",
    "Microsoft.VisualStudio.VC.MSBuild.v170.x86.v143,version=17.14.36015.10,productarch=neutral",
)


def safe_relative(value: str, *, decode_uri: bool = False) -> str:
    """Decode OPC components once and reject Windows/path aliases."""
    if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value:
        raise AgentToolError("Unsafe relative path.")
    components = value.split("/")
    result = []
    for component in components:
        if decode_uri:
            if re.search(r"%(?![0-9a-fA-F]{2})", component):
                raise AgentToolError("Malformed URI escaping.")
            try:
                component = unquote_to_bytes(component).decode("utf-8", errors="strict")
            except UnicodeError as exc:
                raise AgentToolError("Invalid UTF-8 OPC path.") from exc
        if (not component or component in (".", "..") or component[-1:] in (".", " ")
                or any(c in '<>:"|?*/\\%' or ord(c) < 32 for c in component)
                or re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])", component.split(".")[0])):
            raise AgentToolError("Unsafe or ambiguous Windows path component.")
        result.append(component)
    return "/".join(result)


def _mapped_components(decoded: str) -> list[str]:
    parts = decoded.split("/")
    if len(parts) >= 2 and parts[0] == "Contents":
        parts[1] = ROOT_SPELLINGS.get(parts[1], parts[1])
    return parts


def contents_destination(member: str) -> str | None:
    parts = _mapped_components(safe_relative(member, decode_uri=True))
    if parts[0] != "Contents":
        return None
    if len(parts) < 3 or parts[1] not in ALLOWED_ROOTS:
        raise AgentToolError(f"Unreviewed Contents root {parts[1:2]!r}; mapping must be inspected.")
    return "/".join(parts[1:])


def checked_path(path: Path, *, must_exist: bool = True) -> Path:
    """Check ancestors before resolving, including Windows junctions."""
    if ".." in path.parts:
        raise AgentToolError("Input/output paths may not contain parent traversal.")
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current /= component
        try:
            attributes = current.lstat()
        except FileNotFoundError:
            if must_exist:
                raise AgentToolError("Required input path is missing.")
            continue
        if stat.S_ISLNK(attributes.st_mode) or getattr(attributes, "st_file_attributes", 0) & 0x400:
            raise AgentToolError("Reparse points are not permitted in input/output ancestry.")
    return absolute


def stream_hash(stream: BinaryIO) -> str:
    digest = hashlib.sha256()
    while block := stream.read(1024 * 1024):
        digest.update(block)
    return digest.hexdigest()


def _regular_entry(entry: ZipInfo) -> bool:
    kind = stat.S_IFMT(entry.external_attr >> 16)
    return kind in (0, stat.S_IFREG) and not (entry.external_attr & 0x400)


def _register_components(value: str, aliases: dict[str, str]) -> None:
    pieces = value.split("/")
    for index in range(1, len(pieces) + 1):
        prefix = "/".join(pieces[:index])
        previous = aliases.setdefault(prefix.casefold(), prefix)
        if previous != prefix:
            raise AgentToolError(f"Case-aliased path component: {previous!r} versus {prefix!r}.")


def inspect_package(path: Path, package_relative: str) -> dict:
    """Inspect a VSIX as data, binding exact ZIP member names to raw hashes."""
    path = checked_path(path)
    before = path.stat()
    if not path.is_file() or before.st_size > MAX_PACKAGE_BYTES or before.st_nlink != 1:
        raise AgentToolError("A bounded regular VSIX file without hardlinks is required.")
    files = []
    names: set[str] = set()
    component_aliases: dict[str, str] = {}
    expanded = 0
    with path.open("rb") as source:
        package_hash = stream_hash(source)
        source.seek(0)
        with ZipFile(source) as archive:
            if len(archive.infolist()) > MAX_PARTS:
                raise AgentToolError("VSIX member count exceeds the bounded plan limit.")
            for entry in archive.infolist():
                if entry.is_dir():
                    decoded = safe_relative(entry.filename[:-1], decode_uri=True)
                    _register_components("/".join(_mapped_components(decoded)), component_aliases)
                    continue
                decoded = safe_relative(entry.filename, decode_uri=True)
                _register_components("/".join(_mapped_components(decoded)), component_aliases)
                if decoded.casefold() in names:
                    raise AgentToolError("Duplicate or case-aliased VSIX part.")
                names.add(decoded.casefold())
                if not _regular_entry(entry) or entry.flag_bits & 1:
                    raise AgentToolError("Nonregular or encrypted VSIX member.")
                if entry.file_size > MAX_PART_BYTES:
                    raise AgentToolError("VSIX member size exceeds the bounded plan limit.")
                expanded += entry.file_size
                if expanded > MAX_EXPANDED_BYTES:
                    raise AgentToolError("Expanded VSIX size exceeds the bounded plan limit.")
                destination = contents_destination(entry.filename)
                if destination is None:
                    continue
                with archive.open(entry) as part:
                    digest = stream_hash(part)
                files.append({"destination": destination, "bytes": entry.file_size, "sha256": digest,
                    "package": package_relative, "package_sha256": package_hash,
                    "member": entry.filename, "part_uri": "/" + entry.filename})
        source.seek(0)
        if stream_hash(source) != package_hash:
            raise AgentToolError("Package bytes changed during inspection.")
    after = path.stat()
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise AgentToolError("Package identity changed during inspection.")
    return {"package": package_relative, "bytes": before.st_size, "sha256": package_hash,
        "files": sorted(files, key=lambda item: item["destination"])}


def merge_files(packages: list[dict]) -> list[dict]:
    """Merge exact destinations only when their byte identities agree."""
    files: dict[str, dict] = {}
    aliases: dict[str, str] = {}
    components: dict[str, str] = {}
    total = 0
    for package in packages:
        for item in package["files"]:
            destination = safe_relative(item["destination"])
            _register_components(destination, components)
            alias = destination.casefold()
            if alias in aliases and aliases[alias] != destination:
                raise AgentToolError("Case-aliased destination across packages.")
            aliases[alias] = destination
            provenance = {key: item[key] for key in ("package", "package_sha256", "member", "part_uri")}
            if destination in files:
                previous = files[destination]
                if (previous["bytes"], previous["sha256"]) != (item["bytes"], item["sha256"]):
                    raise AgentToolError("Conflicting bytes for one installed destination.")
                previous["sources"].append(provenance)
            else:
                files[destination] = {"destination": destination, "bytes": item["bytes"],
                    "sha256": item["sha256"], "sources": [provenance]}
                total += item["bytes"]
                if total > MAX_EXPANDED_BYTES or len(files) > MAX_PARTS:
                    raise AgentToolError("Merged candidate exceeds bounded planning limits.")
    destinations = set(files)
    for destination in destinations:
        pieces = destination.split("/")
        if any("/".join(pieces[:i]).casefold() in aliases for i in range(1, len(pieces))):
            raise AgentToolError("A destination is both a file and an ancestor directory.")
    return [files[name] for name in sorted(files)]


def compare_attested_files(plan: dict, attested_files: dict) -> dict:
    """Compare a future policy's file map; this never establishes its authority.

    Input shape: {package_sha256: {exact_zip_member: {bytes, sha256}}}.
    Cryptographic publisher/time/revocation/root policy is a separate gate.
    """
    missing = []
    for item in plan["files"]:
        for source in item["sources"]:
            claims = attested_files.get(source["package_sha256"], {}).get(source["member"])
            if claims != {"bytes": item["bytes"], "sha256": item["sha256"]}:
                missing.append({"package": source["package"], "member": source["member"]})
    return {"all_consumed_bytes_match_supplied_map": not missing,
        "missing_or_mismatched": missing, "authority_verified": False}


def validate_plan(plan: dict) -> dict:
    """Validate internal mapping consistency; no signature authority is inferred."""
    if (plan.get("schema") != SCHEMA or plan.get("status") != "PLAN_NOT_APPROVED"
            or plan.get("execution_authorized") is not False
            or plan.get("msvc_toolset_version") != TOOLSET
            or plan.get("windows_sdk_version") != SDK_VERSION):
        raise AgentToolError("Invalid or falsely promoted preparation plan.")
    packages = {}
    for package in plan["packages"]:
        name = safe_relative(package["package"])
        if name in packages or not re.fullmatch(r"[a-f0-9]{64}", package["sha256"]):
            raise AgentToolError("Ambiguous package identity in plan.")
        packages[name] = package
    expanded = []
    for row in plan["files"]:
        if (not isinstance(row["bytes"], int) or isinstance(row["bytes"], bool)
                or row["bytes"] < 0 or not re.fullmatch(r"[a-f0-9]{64}", row["sha256"])
                or not row["sources"]):
            raise AgentToolError("Invalid consumed file identity in plan.")
        for source in row["sources"]:
            package = packages.get(source["package"])
            if (package is None or source["package_sha256"] != package["sha256"]
                    or source["part_uri"] != "/" + source["member"]
                    or contents_destination(source["member"]) != row["destination"]):
                raise AgentToolError("Source-to-destination mapping differs in plan.")
            expanded.append({"files": [{key: value for key, value in row.items() if key != "sources"} | source]})
    if (merge_files(expanded) != plan["files"] or plan["file_count"] != len(plan["files"])
            or plan["bytes"] != sum(item["bytes"] for item in plan["files"])):
        raise AgentToolError("Plan inventory is internally inconsistent.")
    return {"mapping_consistent": True, "authority_verified": False}


def role_requirements(files: list[dict]) -> dict:
    names = {item["destination"] for item in files}
    tools = f"VC/Tools/MSVC/{TOOLSET}"
    required = {
        "selector": "VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt",
        "selector_v143": "VC/Auxiliary/Build/Microsoft.VCToolsVersion.v143.default.txt",
        "vcvars": "VC/Auxiliary/Build/vcvarsall.bat",
        "vsdevcmd": "Common7/Tools/VsDevCmd.bat",
        "msbuild": "MSBuild/Current/Bin/amd64/MSBuild.exe",
        "vc_targets": "MSBuild/Microsoft/VC/v170/Microsoft.Cpp.targets",
        "vc_props": "MSBuild/Microsoft/VC/v170/Microsoft.Cpp.Default.props",
        "dia_x64": "DIA SDK/bin/amd64/msdia140.dll",
        "headers": tools + "/include/vcruntime.h",
    }
    for target in ("x64", "x86"):
        for executable in ("cl.exe", "link.exe", "lib.exe", "nmake.exe"):
            required[f"{target}_{executable}"] = f"{tools}/bin/Hostx64/{target}/{executable}"
        for library in ("libcmt.lib", "libvcruntime.lib", "libcpmt.lib", "msvcrt.lib", "vcruntime.lib", "msvcprt.lib", "oldnames.lib"):
            required[f"{target}_{library}"] = f"{tools}/lib/{target}/{library}"
        platform = "Win32" if target == "x86" else "x64"
        required[f"{target}_v143"] = f"MSBuild/Microsoft/VC/v170/Platforms/{platform}/PlatformToolsets/v143/Toolset.props"
    return {"required_paths": required,
        "missing_roles": {role: name for role, name in required.items() if name not in names},
        "limits": "Presence is not dependency closure, selector content verification, ABI, loading or native execution qualification."}


def plan_layout(layout: Path, packages: tuple[str, ...] = OBSERVED_PACKAGES) -> dict:
    layout = checked_path(layout)
    if not layout.is_dir() or not packages or len(set(packages)) != len(packages):
        raise AgentToolError("An input directory and unique explicit package selection are required.")
    observed = []
    for package in sorted(packages):
        if safe_relative(package) != package or "/" in package:
            raise AgentToolError("Select an exact single package directory name.")
        relative = package + "/payload.vsix"
        observed.append(inspect_package(layout / relative, relative))
    files = merge_files(observed)
    plan = {"schema": SCHEMA, "status": "PLAN_NOT_APPROVED", "execution_authorized": False,
        "msvc_toolset_version": TOOLSET,
        "roots": {"vs": "<FRESH-OWNED-VS-ROOT>", "sdk": "<SEPARATE-APPROVED-SDK-ROOT>"},
        "windows_sdk_version": SDK_VERSION,
        "packages": [{key: value for key, value in package.items() if key != "files"} for package in observed],
        "files": files, "roles": role_requirements(files),
        "file_count": len(files), "bytes": sum(item["bytes"] for item in files),
        "pending": ["Publisher/RFC3161/time/revocation/root policy for every package and consumed part",
            "Exact selector contents and complete native dependency closure including FileTracker role",
            "Provisioning validation and ordinary native build tests; no host VS/vswhere fallback"]}
    validate_plan(plan)
    return plan


def file_identity(path: Path) -> dict:
    path = checked_path(path)
    before = path.stat()
    if not path.is_file() or before.st_nlink != 1:
        raise AgentToolError("A regular input file without hardlinks is required.")
    with path.open("rb") as stream:
        digest = stream_hash(stream)
    after = path.stat()
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise AgentToolError("File changed during identity verification.")
    return {"bytes": after.st_size, "sha256": digest}


def _identity_equals(path: Path, record: dict) -> None:
    if file_identity(path) != {key: record[key] for key in ("bytes", "sha256")}:
        raise AgentToolError(f"Input identity mismatch: {path.name}")


def _repo_file(relative: str) -> Path:
    return checked_path(ROOT / safe_relative(relative))


def _sdk_expected() -> list[dict]:
    # Deferred import: build_math_native consumes load_toolchain in its build
    # path. Its canonical SDK mapping/extractor remains the single authority.
    from tools.agent.build_math_native import INPUTS
    names = ("microsoft.windows.sdk.cpp.10.0.28000.2270.nupkg",
        "microsoft.windows.sdk.cpp.x64.10.0.28000.2270.nupkg",
        "microsoft.windows.sdk.cpp.x86.10.0.28000.2270.nupkg")
    return [{"file": name, "sha256": INPUTS[name]["sha256"]} for name in names]


def _validate_manifest(manifest: dict) -> None:
    if (manifest.get("schema") != MANIFEST_SCHEMA or manifest.get("toolset") != TOOLSET
            or manifest.get("sdk_version") != SDK_VERSION or manifest.get("python_archive") != PYTHON_ARCHIVE):
        raise AgentToolError("Registered native input manifest has an unsupported contract.")
    packages = manifest["packages"]
    expected = {name + "/payload.vsix" for name in OBSERVED_PACKAGES}
    if len(packages) != len(expected) or {p["package"] for p in packages} != expected:
        raise AgentToolError("Registered manifest must cover the complete reviewed package selection.")
    for record in packages:
        if (not re.fullmatch(r"[a-f0-9]{64}", record["sha256"])
                or not isinstance(record["bytes"], int) or record["bytes"] <= 0 or not record["members"]):
            raise AgentToolError("Invalid registered package identity.")
        for member, identity in record["members"].items():
            if (contents_destination(member) is None or set(identity) != {"bytes", "sha256"}
                    or not isinstance(identity["bytes"], int) or identity["bytes"] < 0
                    or not re.fullmatch(r"[a-f0-9]{64}", identity["sha256"])):
                raise AgentToolError("Invalid registered consumed member identity.")
    sdk = sorted(manifest["sdk_packages"], key=lambda item: item["file"])
    if [{key: item[key] for key in ("file", "sha256")} for item in sdk] != sorted(_sdk_expected(), key=lambda item: item["file"]):
        raise AgentToolError("Registered SDK inputs differ from the canonical fixed packages.")
    evidence = manifest["evidence"]
    required_evidence = [*evidence["files"], evidence["reviewer"], evidence["policy_source"]]
    if not evidence["files"]:
        raise AgentToolError("Independent qualification evidence is required.")
    for record in required_evidence:
        _identity_equals(_repo_file(record["path"]), record)


def require_execution_approval(*_args: object, **_kwargs: object) -> dict:
    """Load only the exact manifest promoted by a reviewed source-level pin."""
    if REGISTERED_MANIFEST_SHA256 is None:
        raise AgentToolError("BLOCKED_NATIVE_ADMISSION: no reviewed source-level manifest pin; JSON VERIFIED fields cannot enable provisioning or execution.")
    if not re.fullmatch(r"[a-f0-9]{64}", REGISTERED_MANIFEST_SHA256):
        raise AgentToolError("Invalid source-level native manifest pin.")
    path = _repo_file(MANIFEST_RELATIVE)
    if file_identity(path)["sha256"] != REGISTERED_MANIFEST_SHA256:
        raise AgentToolError("Registered native manifest SHA256 differs from its source pin.")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    _validate_manifest(manifest)
    return manifest


def _manifest_plan_files(manifest: dict) -> list[dict]:
    packages = []
    for record in manifest["packages"]:
        files = [{"destination": contents_destination(member), "package": record["package"],
            "package_sha256": record["sha256"], "member": member, "part_uri": "/" + member, **identity}
            for member, identity in sorted(record["members"].items())]
        packages.append({"files": files})
    return merge_files(packages)


def _sdk_records(paths: list[Path]) -> list[dict]:
    from tools.agent.build_math_native import sdk_member_path
    packages = []
    for path in paths:
        records = []
        aliases = {}
        names = set()
        expanded = 0
        package_hash = file_identity(path)["sha256"]
        with ZipFile(path) as archive:
            if len(archive.infolist()) > MAX_PARTS:
                raise AgentToolError("SDK archive has too many members.")
            for item in archive.infolist():
                member_name = safe_relative(item.filename.rstrip("/"))
                if item.is_dir():
                    continue
                if member_name.casefold() in names:
                    raise AgentToolError("Duplicate SDK archive member.")
                names.add(member_name.casefold())
                if not _regular_entry(item) or item.flag_bits & 1 or item.file_size > MAX_PART_BYTES:
                    raise AgentToolError("Unsafe SDK archive member.")
                expanded += item.file_size
                if expanded > MAX_EXPANDED_BYTES:
                    raise AgentToolError("SDK expansion exceeds the bounded limit.")
                relative = sdk_member_path(item.filename)
                if relative is None:
                    continue
                destination = safe_relative(relative.as_posix())
                _register_components(destination, aliases)
                with archive.open(item) as stream:
                    digest = stream_hash(stream)
                records.append({"destination": destination, "bytes": item.file_size, "sha256": digest,
                    "package": path.name, "package_sha256": package_hash,
                    "member": item.filename, "part_uri": "/" + item.filename})
        if file_identity(path)["sha256"] != package_hash:
            raise AgentToolError("SDK archive changed while deriving its member map.")
        packages.append({"files": records})
    return merge_files(packages)


def _python_records(path: Path) -> list[dict]:
    original = file_identity(path)
    files = []
    aliases = {}
    names = set()
    expanded = 0
    with tarfile.open(path, mode="r:gz") as archive:
        for index, member in enumerate(archive):
            if index >= MAX_PARTS:
                raise AgentToolError("Python archive has too many members.")
            relative = safe_relative(member.name.rstrip("/"))
            parts = relative.split("/")
            if parts[0] != "python":
                raise AgentToolError("Python archive root differs from the fixed producer layout.")
            if member.isdir():
                continue
            if not member.isfile() or len(parts) < 2 or member.size > MAX_PART_BYTES:
                raise AgentToolError("Nonregular or oversized Python archive member.")
            destination = "/".join(parts[1:])
            _register_components(destination, aliases)
            if destination.casefold() in names:
                raise AgentToolError("Duplicate Python archive member.")
            names.add(destination.casefold())
            expanded += member.size
            if expanded > MAX_EXPANDED_BYTES:
                raise AgentToolError("Python archive expansion exceeds the bounded limit.")
            stream = archive.extractfile(member)
            if stream is None:
                raise AgentToolError("Python file stream is absent.")
            with stream:
                digest = stream_hash(stream)
            files.append({"destination": destination, "member": member.name,
                "bytes": member.size, "sha256": digest})
    if file_identity(path) != original:
        raise AgentToolError("Python archive changed while deriving its member map.")
    return sorted(files, key=lambda item: item["destination"])


def plan_support_inputs(sdk_packages: list[Path], python_archive: Path) -> dict:
    """Inspect fixed SDK/Python archive data without provisioning or admission."""
    expected = {record["file"]: record for record in _sdk_expected()}
    if len(sdk_packages) != len(expected) or {path.name for path in sdk_packages} != set(expected):
        raise AgentToolError("Support planning requires exactly the three fixed SDK package files.")
    packages = []
    for path in sorted(sdk_packages):
        path = checked_path(path)
        identity = file_identity(path)
        if identity["sha256"] != expected[path.name]["sha256"]:
            raise AgentToolError("Support SDK package differs from the canonical source pin.")
        packages.append({"file": path.name, "path": path.relative_to(ROOT).as_posix(), **identity})
    python_archive = checked_path(python_archive)
    if python_archive.name != PYTHON_ARCHIVE["file"]:
        raise AgentToolError("The exact fixed Python archive filename is required.")
    _identity_equals(python_archive, PYTHON_ARCHIVE)
    sdk = _sdk_records([ROOT / record["path"] for record in packages])
    python = _python_records(python_archive)
    return {"status": "SUPPORT_INPUT_PLAN_NOT_APPROVED", "authority_verified": False,
        "sdk_packages": packages,
        "python_archive": {"path": python_archive.relative_to(ROOT).as_posix(), **PYTHON_ARCHIVE},
        "sdk_files": sdk, "python_files": python,
        "sdk_file_count": len(sdk), "python_file_count": len(python),
        "limits": "Archive identity/member maps only; no extraction, code execution, ABI qualification, legal approval or admission."}


def _archive_inputs(manifest: dict, sdk_inputs: Path, python_archive: Path) -> dict:
    sdk = []
    for record in manifest["sdk_packages"]:
        path = checked_path(sdk_inputs / safe_relative(record["file"]))
        _identity_equals(path, record)
        sdk.append({"path": path.relative_to(ROOT).as_posix(), **record})
    python_archive = checked_path(python_archive)
    _identity_equals(python_archive, manifest["python_archive"])
    return {"sdk_packages": sorted(sdk, key=lambda item: item["file"]),
        "python_archive": {"path": python_archive.relative_to(ROOT).as_posix(), **manifest["python_archive"]}}


def _expanded_expected(manifest: dict, inputs: dict) -> tuple[dict, list[dict], list[dict]]:
    expected = {"vs/" + row["destination"]: {key: row[key] for key in ("bytes", "sha256")}
        for row in _manifest_plan_files(manifest)}
    sdk_paths = [_repo_file(record["path"]) for record in inputs["sdk_packages"]]
    for path, record in zip(sdk_paths, inputs["sdk_packages"], strict=True):
        _identity_equals(path, record)
    sdk = _sdk_records(sdk_paths)
    python_path = _repo_file(inputs["python_archive"]["path"])
    _identity_equals(python_path, inputs["python_archive"])
    python = _python_records(python_path)
    for root, rows in (("sdk", sdk), ("python", python)):
        for row in rows:
            expected[root + "/" + row["destination"]] = {key: row[key] for key in ("bytes", "sha256")}
    return dict(sorted(expected.items())), sdk, python


def _tree_inventory(root: Path) -> dict:
    records = {}
    for path in sorted(root.rglob("*")):
        checked_path(path)
        if path.is_file() and path != root / "TOOLCHAIN-LOCK.json":
            records[path.relative_to(root).as_posix()] = file_identity(path)
    return records


def _toolchain_view(root: Path, lock: dict) -> dict:
    roots = {name: root / name for name in ("vs", "sdk", "python")}
    directories = {"vc_tools": roots["vs"] / f"VC/Tools/MSVC/{TOOLSET}",
        "vc_targets": roots["vs"] / "MSBuild/Microsoft/VC/v170",
        "sdk_include": roots["sdk"] / f"Include/{SDK_VERSION}",
        "sdk_lib": roots["sdk"] / f"Lib/{SDK_VERSION}",
        "sdk_bin": roots["sdk"] / f"bin/{SDK_VERSION}/x64",
        "python_include": roots["python"] / "include", "python_lib": roots["python"] / "libs"}
    tools = {name: directories["vc_tools"] / f"bin/Hostx64/x64/{name}.exe" for name in ("cl", "lib", "link", "nmake")}
    tools.update({"msbuild": roots["vs"] / "MSBuild/Current/Bin/amd64/MSBuild.exe",
        "python": roots["python"] / "python.exe"})
    return {"roots": roots, "directories": directories, "tools": tools, "lock": lock}


def _validate_installed_roles(root: Path, lock: dict) -> dict:
    roles = role_requirements(_manifest_plan_files(require_execution_approval()))
    if roles["missing_roles"]:
        raise AgentToolError("A required native role is missing from the approved inputs.")
    for name in ("Microsoft.VCToolsVersion.default.txt", "Microsoft.VCToolsVersion.v143.default.txt"):
        if (root / "vs/VC/Auxiliary/Build" / name).read_text(encoding="utf-8-sig").strip() != TOOLSET:
            raise AgentToolError("Installed selector differs from the reviewed physical toolset.")
    result = _toolchain_view(root, lock)
    if any(not path.is_dir() for path in result["directories"].values()) or any(not path.is_file() for path in result["tools"].values()):
        raise AgentToolError("The isolated SDK/Python/native role layout is incomplete.")
    return result


def load_toolchain(lock_path: Path, expected_sha256: str) -> dict:
    """Check source-pinned inputs and the entire owned tree before every build."""
    manifest = require_execution_approval()
    lock_path = checked_path(lock_path)
    root = lock_path.parent
    root.relative_to(ROOT / "dist")
    if lock_path.name != "TOOLCHAIN-LOCK.json" or file_identity(lock_path)["sha256"] != expected_sha256:
        raise AgentToolError("Toolchain lock identity differs from its explicit caller pin.")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if (lock.get("schema") != LOCK_SCHEMA or lock.get("manifest_sha256") != REGISTERED_MANIFEST_SHA256
            or lock.get("msvc_toolset_version") != TOOLSET or lock.get("windows_sdk_version") != SDK_VERSION
            or lock.get("roots") != {name: name for name in ("vs", "sdk", "python")}):
        raise AgentToolError("Toolchain lock scope differs from the registered inputs.")
    inputs = lock["inputs"]
    if ([{key: item[key] for key in ("file", "bytes", "sha256")} for item in inputs["sdk_packages"]]
            != sorted(manifest["sdk_packages"], key=lambda item: item["file"])
            or {key: inputs["python_archive"][key] for key in ("file", "bytes", "sha256")} != manifest["python_archive"]):
        raise AgentToolError("Toolchain input archive identities differ from the registered manifest.")
    expected, _, _ = _expanded_expected(manifest, inputs)
    if lock.get("files") != expected or _tree_inventory(root) != expected:
        raise AgentToolError("Full isolated toolchain file inventory differs from approved source inputs.")
    return _validate_installed_roles(root, lock)


def _write_file(root: Path, relative: str, data: bytes, expected: dict) -> None:
    if {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()} != {key: expected[key] for key in ("bytes", "sha256")}:
        raise AgentToolError("Archive bytes changed before candidate write.")
    path = checked_path(root / safe_relative(relative), must_exist=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def extract_candidate(layout: Path, plan: dict, destination: Path, attested_files: dict | None = None,
        *, sdk_inputs: Path | None = None, python_archive: Path | None = None) -> Path:
    """Provision only from a source-pinned manifest into a fresh owned directory.

    No installer, executable, compiler, venv or acquired code is invoked. On
    failure the partial directory is retained, never removed or reused.
    attested_files is retained only for API compatibility and grants no trust.
    """
    manifest = require_execution_approval()
    validate_plan(plan)
    approved_files = _manifest_plan_files(manifest)
    approved_packages = [{key: row[key] for key in ("package", "bytes", "sha256")} for row in manifest["packages"]]
    if plan["files"] != approved_files or plan["packages"] != sorted(approved_packages, key=lambda item: item["package"]):
        raise AgentToolError("Observed plan differs from source-pinned package/member identities.")
    if sdk_inputs is None or python_archive is None:
        raise AgentToolError("Explicit fixed SDK packages and Python archive are required.")
    layout = checked_path(layout)
    inputs = _archive_inputs(manifest, checked_path(sdk_inputs), python_archive)
    expected, sdk_records, python_records = _expanded_expected(manifest, inputs)
    destination = checked_path(destination, must_exist=False)
    destination.relative_to(ROOT / "dist")
    if destination.exists() or not destination.parent.is_dir():
        raise AgentToolError("Provisioning requires a fresh owned destination and existing parent.")
    destination.mkdir()
    for package in manifest["packages"]:
        path = checked_path(layout / package["package"])
        _identity_equals(path, package)
        with ZipFile(path) as archive:
            for member, identity in package["members"].items():
                relative = "vs/" + contents_destination(member)
                target = destination / relative
                if target.exists():
                    _identity_equals(target, identity)
                else:
                    _write_file(destination, relative, archive.read(member), identity)
        _identity_equals(path, package)
    from tools.agent.build_math_native import extract_sdk, verify_sdk
    sdk_paths = [_repo_file(record["path"]) for record in inputs["sdk_packages"]]
    extract_sdk(sdk_paths, destination / "sdk")
    verified_sdk = verify_sdk(sdk_paths, destination / "sdk")
    if verified_sdk != {row["destination"]: {key: row[key] for key in ("bytes", "sha256")} for row in sdk_records}:
        raise AgentToolError("Canonical SDK extraction differs from its validated map.")
    with tarfile.open(python_archive, "r:gz") as archive:
        for row in python_records:
            stream = archive.extractfile(row["member"])
            if stream is None:
                raise AgentToolError("Python archive stream disappeared.")
            with stream:
                _write_file(destination, "python/" + row["destination"], stream.read(), row)
    for path, record in zip(sdk_paths, inputs["sdk_packages"], strict=True):
        _identity_equals(path, record)
    _identity_equals(python_archive, inputs["python_archive"])
    if _tree_inventory(destination) != expected:
        raise AgentToolError("Provisioned bytes differ from the complete approved inventory.")
    lock = {"schema": LOCK_SCHEMA, "manifest_sha256": REGISTERED_MANIFEST_SHA256,
        "msvc_toolset_version": TOOLSET, "windows_sdk_version": SDK_VERSION,
        "roots": {name: name for name in ("vs", "sdk", "python")}, "files": expected, "inputs": inputs}
    lock_path = destination / "TOOLCHAIN-LOCK.json"
    with lock_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(lock, stream, indent=2, sort_keys=True)
        stream.write("\n")
    _validate_installed_roles(destination, lock)
    return lock_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="Fresh JSON plan; never a toolchain lock.")
    parser.add_argument("--package", action="append", help="Exact observed directory; repeated explicit selection replaces the default.")
    parser.add_argument("--provision", action="store_true", help="Requires a reviewed source-pinned manifest; never runs acquired tools.")
    parser.add_argument("--destination", type=Path, default=ROOT / "dist/r4toolchain")
    parser.add_argument("--sdk-inputs", type=Path)
    parser.add_argument("--sdk-package", type=Path, action="append", help="Optional data-only support plan; exactly the three fixed packages.")
    parser.add_argument("--python-archive", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.provision:
            require_execution_approval()
        output = checked_path(args.out, must_exist=False)
        output.relative_to(ROOT)
        if output.exists() or not output.parent.is_dir():
            raise AgentToolError("Plan needs an existing owned parent and a fresh output file.")
        plan = plan_layout(args.layout, tuple(args.package) if args.package else OBSERVED_PACKAGES)
        if not args.provision and (args.sdk_package or args.sdk_inputs or args.python_archive):
            if args.sdk_package and args.sdk_inputs:
                raise AgentToolError("Use explicit SDK packages or their input directory, not both.")
            paths = args.sdk_package or ([args.sdk_inputs / record["file"] for record in _sdk_expected()] if args.sdk_inputs else [])
            if args.python_archive is None:
                raise AgentToolError("Support planning requires the fixed Python archive too.")
            plan["support_inputs"] = plan_support_inputs(paths, args.python_archive)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(plan, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(f"PLAN_NOT_APPROVED; FILES={plan['file_count']}; BYTES={plan['bytes']}")
        if args.provision:
            lock = extract_candidate(args.layout, plan, args.destination,
                sdk_inputs=args.sdk_inputs, python_archive=args.python_archive)
            print(f"PROVISIONED_LOCK_SHA256={file_identity(lock)['sha256']}")
        return 0
    except (AgentToolError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
